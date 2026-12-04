"""Independent multi-level cognitive learner dynamics and trace-driven simulator.

Provides:
1. QuestionBank: loader for the expanded L0 -> L1 -> L2 -> L3 KG hierarchy and
   5,760-question benchmark bank, plus exact response grading.
2. Dual-trace skill dynamics (conceptual schema + short-term working activation,
   within-course & cross-course prerequisite readiness, 7 heterogeneous learning
   curve families, stretched-exponential forgetting, consolidation spacing,
   misconception resolution, and relearning savings).
3. Multi-level evaluator reference aggregators for L3 skill, L2 macro-topic,
   and L1 course mastery on consistent [0, 1] probability scales.
4. SimulatedLearnerEnvironment: trace-driven, engine-agnostic interaction simulator
   producing hints (0..2), retries, submission times (`active_ms`, `null`, `0`),
   solution reveals, skips, `not_covered`, and abandons.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from experiments.prototype_2.simulated_learner_suite_4x.archetypes import LearnerCognitiveProfile


REFERENCE_SCALE_ID = "latent_skill_mastery_prob_0_1"
REFERENCE_SCALE_L2_ID = "latent_l2_topic_mastery_prob_0_1"
REFERENCE_SCALE_L1_ID = "latent_l1_course_mastery_prob_0_1"
_PLAT_LEVELS = (0.16, 0.42, 0.68, 0.89)


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


def _stable_seed(*parts: object) -> int:
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def parse_utc(ts: str) -> datetime:
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    dt = datetime.fromisoformat(ts)
    if dt.tzinfo is None:
        raise ValueError(f"Timestamp must be timezone-aware: {ts}")
    return dt.astimezone(timezone.utc)


def fmt_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class QuestionBank:
    """Versioned multi-level KG catalog and question bank loader."""

    def __init__(self, bank_dir: Path, skill_scopes: Path | None = None, *, durable_recall: bool = False):
        self.bank_dir = Path(bank_dir)
        self.skills_path = self.bank_dir / "skills.json"
        self.questions_path = self.bank_dir / "questions.jsonl"
        self.courses_path = self.bank_dir / "courses.json"
        self.topics_l2_path = self.bank_dir / "topics_l2.json"
        self.goals_path = self.bank_dir / "goals.json"

        self.skills: list[dict] = json.loads(self.skills_path.read_text(encoding="utf-8"))
        self.skill_by_id: dict[str, dict] = {s["skill_id"]: s for s in self.skills}
        self.durable_recall = durable_recall
        self.learning_outcomes: dict[str, tuple[str, ...]] = {}
        if skill_scopes is not None:
            with skill_scopes.open(encoding="utf-8") as source:
                for line in source:
                    row = json.loads(line)
                    skill, outcomes = row["skill_id"], row["learning_outcomes"]
                    if (skill in self.learning_outcomes or not isinstance(outcomes, list)
                            or not 1 <= len(outcomes) <= 3
                            or any(not isinstance(outcome, str) or not outcome.strip() for outcome in outcomes)
                            or len(set(outcomes)) != len(outcomes)):
                        raise ValueError(f"Invalid learning outcomes for {skill}")
                    self.learning_outcomes[skill] = tuple(outcomes)
            if self.learning_outcomes.keys() != self.skill_by_id.keys():
                raise ValueError("Learning outcomes must cover exactly the skills in the bank")
        self.skills_by_course: dict[str, list[str]] = {}
        self.skills_by_l2: dict[str, list[str]] = {}
        for s in self.skills:
            self.skills_by_course.setdefault(s["course_id"], []).append(s["skill_id"])
            if "l2_id" in s and s["l2_id"]:
                self.skills_by_l2.setdefault(s["l2_id"], []).append(s["skill_id"])
        for cid in self.skills_by_course:
            self.skills_by_course[cid].sort()
        for l2_id in self.skills_by_l2:
            self.skills_by_l2[l2_id].sort()

        self.courses: list[dict] = (
            json.loads(self.courses_path.read_text(encoding="utf-8"))
            if self.courses_path.exists()
            else []
        )
        self.course_by_id: dict[str, dict] = {c["course_id"]: c for c in self.courses}

        self.topics_l2: list[dict] = (
            json.loads(self.topics_l2_path.read_text(encoding="utf-8"))
            if self.topics_l2_path.exists()
            else []
        )
        self.l2_by_id: dict[str, dict] = {t["l2_id"]: t for t in self.topics_l2}
        self.l2s_by_course: dict[str, list[str]] = {}
        for t in self.topics_l2:
            self.l2s_by_course.setdefault(t["course_id"], []).append(t["l2_id"])

        self.goals: list[dict] = (
            json.loads(self.goals_path.read_text(encoding="utf-8"))
            if self.goals_path.exists()
            else []
        )
        self.goal_by_id: dict[str, dict] = {g["goal_id"]: g for g in self.goals}

        self.questions: list[dict] = [
            json.loads(line)
            for line in self.questions_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.question_by_id: dict[str, dict] = {q["id"]: q for q in self.questions}

        # Deterministic family-level difficulty variance so items of equal integer
        # difficulty exhibit realistic natural variation.
        self.family_jitter: dict[str, float] = {}
        for q in self.questions:
            fam = q["family"]
            if fam not in self.family_jitter:
                h = _stable_seed("fam_jitter", fam)
                self.family_jitter[fam] = ((h % 1000) / 999.0 - 0.5) * 0.07

    def learning_gain_factor(self, skill_id: str) -> float:
        """Sensitivity settings for one, two or three outcomes. Question difficulty uses the bank as before."""
        outcomes = self.learning_outcomes.get(skill_id)
        return (1.6, 1.0, 0.75)[len(outcomes) - 1] if outcomes else 1.0

    def topo_order(self, course_ids: tuple[str, ...] | list[str] | None = None) -> list[str]:
        allowed = (
            set(self.skill_by_id)
            if course_ids is None
            else {s["skill_id"] for s in self.skills if s["course_id"] in set(course_ids)}
        )
        order: list[str] = []
        seen: set[str] = set()

        def visit(sid: str, stack: set[str]) -> None:
            if sid in seen or sid in stack or sid not in allowed:
                return
            stack.add(sid)
            for p in self.skill_by_id[sid]["prerequisites"]:
                visit(p, stack)
            stack.discard(sid)
            seen.add(sid)
            order.append(sid)

        for sid in sorted(allowed):
            visit(sid, set())
        return order


def grade_response(question: dict, response: object) -> bool:
    """Strictly validate and grade a learner response against the question bank key."""
    fmt = question["format"]
    key = question["answer"]
    if fmt == "numeric":
        if isinstance(response, bool) or not isinstance(response, (int, float)):
            return False
        if isinstance(key, int) and not isinstance(key, bool):
            if isinstance(response, int):
                return response == key
            return abs(float(response) - float(key)) <= 1e-9
        return abs(float(response) - float(key)) <= 1e-6
    if fmt == "mcq":
        if not isinstance(response, list) or len(response) != 1:
            return False
        idx = response[0]
        if isinstance(idx, bool) or not isinstance(idx, int):
            return False
        n_opt = len(question["options"])
        if not (0 <= idx < n_opt):
            return False
        return response == key
    if fmt == "msq":
        if not isinstance(response, list) or len(response) == 0:
            return False
        n_opt = len(question["options"])
        if any(isinstance(x, bool) or not isinstance(x, int) or not (0 <= x < n_opt) for x in response):
            return False
        if len(set(response)) != len(response):
            return False
        return sorted(response) == sorted(key)
    raise ValueError(f"Unsupported question format: {fmt}")


def _make_wrong_response(question: dict, seed: int, exclude: list | None = None) -> object:
    """Generate a plausible, format-valid incorrect response."""
    rng = random.Random(seed)
    fmt = question["format"]
    key = question["answer"]
    excluded = exclude or []

    if fmt == "mcq":
        n_opt = len(question["options"])
        choices = [i for i in range(n_opt) if [i] != key and [i] not in excluded]
        if not choices:
            choices = [i for i in range(n_opt) if [i] != key]
        return [rng.choice(choices)]

    if fmt == "msq":
        n_opt = len(question["options"])
        key_set = set(key)
        candidates: list[list[int]] = []
        if len(key_set) > 1:
            for x in key_set:
                cand = sorted(key_set - {x})
                if cand and cand not in excluded:
                    candidates.append(cand)
        for x in range(n_opt):
            if x not in key_set:
                cand = sorted(key_set | {x})
                if cand not in excluded:
                    candidates.append(cand)
        if not candidates:
            for mask in range(1, 1 << n_opt):
                cand = [i for i in range(n_opt) if (mask >> i) & 1]
                if cand != sorted(key) and cand not in excluded:
                    candidates.append(cand)
        if not candidates:
            candidates = [[i] for i in range(n_opt) if [i] != sorted(key)]
        return rng.choice(candidates)

    if fmt == "numeric":
        if isinstance(key, int) and not isinstance(key, bool):
            deltas = [-2, -1, 1, 2, 3, -3, 10, -10]
            rng.shuffle(deltas)
            for d in deltas:
                cand = key + d
                if cand != key and cand not in excluded:
                    return cand
            if key != 0 and (-key) not in excluded:
                return -key
            return key + rng.randint(4, 25)
        val = float(key)
        if 0.0 <= val <= 1.0:
            cands = [
                round(1.0 - val, 4),
                round(_clamp(val + 0.12, 0.01, 0.99), 4),
                round(_clamp(val * 0.5, 0.01, 0.99), 4),
            ]
        else:
            cands = [round(val * 1.5, 4), round(val * 0.5, 4), round(val + 12.0, 4), round(val - 10.0, 4)]
        for c in cands:
            if abs(c - val) > 1e-3 and c not in excluded:
                return c
        return round(val + rng.uniform(1.5, 9.5), 4)

    raise ValueError(f"Unsupported format: {fmt}")


@dataclass
class SkillTrajectoryState:
    """Mutable cognitive state of one L3 skill during timeline simulation."""

    conceptual: float
    activation: float
    base_conceptual: float
    base_activation: float
    base_at: datetime
    exposures: float
    spaced_sessions: int
    insight_acc: float
    plateau_stage: int
    dormant: float
    misconception: float
    last_practiced_at: datetime | None = None
    last_updated_at: datetime | None = None
    last_session_day: str | None = None
    has_been_studied: bool = False
    wrong_streak: int = 0


def init_skill_states(
    profile: LearnerCognitiveProfile,
    bank: QuestionBank,
    course_ids: tuple[str, ...] | list[str],
    starts_at: datetime,
    case_seed: int,
) -> dict[str, SkillTrajectoryState]:
    """Initialize latent cognitive states for all enrolled L3 skills via L1 -> L2 -> L3 priors."""
    rng = random.Random(case_seed)
    order = bank.topo_order(course_ids)
    gapped = set(profile.gapped_skills)
    states: dict[str, SkillTrajectoryState] = {}

    for sid in order:
        sk = bank.skill_by_id[sid]
        cid = sk["course_id"]
        l2_id = sk.get("l2_id", "")
        base = profile.course_aptitudes.get(cid, 0.30)
        l2_off = profile.l2_offsets.get(l2_id, 0.0)
        l3_off = profile.skill_offsets.get(sid, 0.0)

        in_case_prereqs = [p for p in sk["prerequisites"] if p in states]
        ext_prereqs = [p for p in sk["prerequisites"] if p not in states]

        if sid in gapped:
            c0 = rng.uniform(0.04, 0.13)
        else:
            raw = base + l2_off + l3_off
            if in_case_prereqs:
                pre_min = min(states[p].conceptual for p in in_case_prereqs)
                pre_mean = sum(states[p].conceptual for p in in_case_prereqs) / len(in_case_prereqs)
                pre_cap = 0.65 * pre_min + 0.35 * pre_mean + 0.22
                raw = min(raw, pre_cap)
            if ext_prereqs:
                # Cross-course unstudied prerequisite mildly constrains starting fluency
                ext_vals = []
                for xp in ext_prereqs:
                    xsk = bank.skill_by_id[xp]
                    xcid = xsk["course_id"]
                    xl2 = xsk.get("l2_id", "")
                    if xp in gapped:
                        ext_vals.append(0.10)
                    else:
                        ext_vals.append(
                            _clamp(profile.course_aptitudes.get(xcid, 0.30) + profile.l2_offsets.get(xl2, 0.0), 0.05, 0.85)
                        )
                ext_cap = 0.65 * min(ext_vals) + 0.35 * (sum(ext_vals) / len(ext_vals)) + 0.24
                raw = min(raw, ext_cap)
            raw -= 0.035 * len(sk["prerequisites"])
            c0 = _clamp(raw, 0.04, 0.88)

        if profile.archetype == "rusty_returner" and sid in profile.dormant_skills:
            dorm = max(c0 + 0.18, profile.dormant_skills[sid])
            dorm = _clamp(dorm, 0.45, 0.88)
            c0 = _clamp(dorm * rng.uniform(0.32, 0.48), 0.12, 0.40)
        else:
            dorm = 0.0

        if profile.curve_family == "step_plateau":
            stage = 0
            for idx, lvl in enumerate(_PLAT_LEVELS):
                if c0 >= lvl - 0.06:
                    stage = idx
        else:
            stage = 0

        misc = profile.misconception_skills.get(sid, 0.0)
        a0 = c0 * 0.25
        states[sid] = SkillTrajectoryState(
            conceptual=c0,
            activation=a0,
            base_conceptual=c0,
            base_activation=a0,
            base_at=starts_at,
            exposures=0.0,
            spaced_sessions=0,
            insight_acc=0.0,
            plateau_stage=stage,
            dormant=dorm,
            misconception=misc,
            last_updated_at=starts_at,
        )
    return states


def _decay_one(
    st: SkillTrajectoryState,
    profile: LearnerCognitiveProfile,
    target_at: datetime,
) -> None:
    if target_at <= st.base_at:
        st.conceptual = st.base_conceptual
        st.activation = st.base_activation
        st.last_updated_at = target_at
        return
    dt_s = (target_at - st.base_at).total_seconds()
    dt_h = dt_s / 3600.0
    dt_d = dt_s / 86400.0

    st.activation = st.base_activation * math.exp(-dt_h / max(1.0, profile.act_tau_hours))

    if st.last_practiced_at is not None and dt_d > 0.05:
        eff_tau = profile.decay_tau_days * (
            (1.0 + profile.consolidation_growth * st.spaced_sessions) ** 0.75
        )
        floor = min(st.base_conceptual, 0.18 + 0.45 * st.base_conceptual)
        retention_factor = math.exp(-((dt_d / max(2.0, eff_tau)) ** profile.decay_nu))
        st.conceptual = floor + (st.base_conceptual - floor) * retention_factor
    else:
        st.conceptual = st.base_conceptual

    st.last_updated_at = target_at


def advance_decay(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    target_at: datetime,
    skill_ids: list[str] | tuple[str, ...] | None = None,
) -> None:
    """Evaluate exact path-independent dual-trace memory decay at `target_at`."""
    if skill_ids is None:
        for st in states.values():
            _decay_one(st, profile, target_at)
    else:
        for sid in skill_ids:
            st = states.get(sid)
            if st is not None:
                _decay_one(st, profile, target_at)


def prereq_readiness(
    states: dict[str, SkillTrajectoryState],
    bank: QuestionBank,
    skill_id: str,
) -> float:
    """Compute readiness from enrolled prerequisite mastery in [0, 1]."""
    prereqs = [p for p in bank.skill_by_id[skill_id]["prerequisites"] if p in states]
    if not prereqs:
        return 1.0
    vals = [0.85 * states[p].conceptual + 0.15 * states[p].activation for p in prereqs]
    return _clamp(0.65 * min(vals) + 0.35 * (sum(vals) / len(vals)), 0.05, 1.0)


def reference_mastery_prob(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    bank: QuestionBank,
    skill_id: str,
) -> float:
    """True unaided solve probability on a canonical medium (difficulty=5.5) L3 item."""
    st = states[skill_id]
    pre = prereq_readiness(states, bank, skill_id)
    if bank.durable_recall:
        strength = _response_strength(st, profile, pre, unassisted=True)
        demand = _question_demand({"difficulty": 5.5, "format": "numeric", "family": ""}, bank)
        return _clamp(_solve_chance(strength, demand, st.misconception, profile.slip_prob), 0.01, 0.99)
    strength = 0.78 * st.conceptual + 0.22 * st.activation
    if pre < 0.55:
        strength *= 0.65 + 0.35 * (pre / 0.55)
    p_base = _sigmoid(5.5 * (strength - 0.50))
    if st.misconception > 0.0:
        p_base *= 1.0 - 0.55 * st.misconception
    p_eff = p_base * (1.0 - 0.4 * profile.slip_prob)
    return _clamp(p_eff, 0.01, 0.99)


def reference_l2_mastery(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    bank: QuestionBank,
    l2_id: str,
) -> float | None:
    """L2 macro-topic reference mastery combining mean & weakest constituent L3 skill."""
    sids = [s for s in bank.skills_by_l2.get(l2_id, []) if s in states]
    if not sids:
        return None
    probs = [reference_mastery_prob(states, profile, bank, sid) for sid in sids]
    val = 0.75 * (sum(probs) / len(probs)) + 0.25 * min(probs)
    return round(_clamp(val, 0.01, 0.99), 6)


def reference_l1_mastery(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    bank: QuestionBank,
    course_id: str,
) -> float | None:
    """L1 course reference mastery aggregating constituent L2 topic masteries."""
    l2_ids = bank.l2s_by_course.get(course_id, [])
    l2_vals = []
    for l2_id in l2_ids:
        v = reference_l2_mastery(states, profile, bank, l2_id)
        if v is not None:
            l2_vals.append(v)
    if l2_vals:
        val = 0.80 * (sum(l2_vals) / len(l2_vals)) + 0.20 * min(l2_vals)
        return round(_clamp(val, 0.01, 0.99), 6)
    sids = [s for s in bank.skills_by_course.get(course_id, []) if s in states]
    if not sids:
        return None
    probs = [reference_mastery_prob(states, profile, bank, sid) for sid in sids]
    return round(_clamp(0.80 * (sum(probs) / len(probs)) + 0.20 * min(probs), 0.01, 0.99), 6)


def _question_demand(question: dict, bank: QuestionBank) -> float:
    """Normalized cognitive demand in [0.08, 0.96]."""
    diff = float(question["difficulty"])
    base = 0.08 + 0.82 * ((diff - 1.0) / 9.0)
    if question["format"] == "msq":
        base += 0.04
    base += bank.family_jitter.get(question["family"], 0.0)
    return _clamp(base, 0.08, 0.96)


def _response_strength(st, profile, readiness: float, *, unassisted: bool) -> float:
    # Activation can support retrieval. Its absence cannot remove already acquired conceptual knowledge.
    strength = st.conceptual + 0.24 * st.activation * (1.0 - st.conceptual)
    if readiness < 0.55:
        strength *= 0.62 + 0.38 * readiness / 0.55
    if unassisted:
        strength -= 0.25 * profile.scaffolding_dependency
    return _clamp(strength, 0.02, 0.98)


def _solve_chance(strength: float, demand: float, misconception: float, slip: float) -> float:
    return _sigmoid(5.5 * (strength - demand)) * (1.0 - 0.60 * misconception) * (1.0 - slip)


def _apply_learning_step(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    bank: QuestionBank,
    skill_id: str,
    question: dict,
    at: datetime,
    is_assessment: bool,
    outcome_correct: bool,
    hints_used: int,
    max_hint_kind: str | None,
    revealed_solution: bool,
    attempts_count: int,
    had_submission: bool,
) -> None:
    """Update skill latent state after an opportunity closes."""
    st = states[skill_id]
    if (bank.durable_recall and is_assessment) or (not had_submission and not revealed_solution):
        return

    day_key = at.date().isoformat()
    is_new_day = st.last_session_day is not None and st.last_session_day != day_key
    if st.last_session_day is None or is_new_day:
        st.spaced_sessions += 1
        st.last_session_day = day_key
    if not is_assessment:
        st.has_been_studied = True
    st.last_practiced_at = at

    pre = prereq_readiness(states, bank, skill_id)
    demand = _question_demand(question, bank)

    if st.misconception > 0.0:
        if revealed_solution or max_hint_kind == "step":
            st.misconception = max(0.0, st.misconception - 0.42)
        elif max_hint_kind == "nudge" or (not outcome_correct and attempts_count >= 2):
            st.misconception = max(0.0, st.misconception - 0.22)
        elif outcome_correct:
            st.misconception = max(0.0, st.misconception - 0.16)

    if outcome_correct:
        st.wrong_streak = 0
    else:
        st.wrong_streak += 1

    if outcome_correct and hints_used == 0 and not revealed_solution:
        feedback_q = 1.05 + 0.25 * max(0.0, demand - st.conceptual)
    elif outcome_correct and hints_used == 1:
        feedback_q = 0.92 * profile.hint_transfer_eff + 0.15
    elif outcome_correct and hints_used == 2 and not revealed_solution:
        feedback_q = 0.72 * profile.hint_transfer_eff
    elif revealed_solution:
        feedback_q = 0.42
    else:
        feedback_q = 0.28 + 0.12 * min(attempts_count, 2)

    if is_assessment:
        feedback_q *= 0.45

    pre_mod = 0.35 + 0.65 * pre
    spacing_mult = profile.spacing_bonus if is_new_day else 1.0

    st.activation = _clamp(
        st.activation + profile.activation_gain * (0.65 + 0.35 * (1.0 if outcome_correct else 0.4)) * (1.0 - st.activation),
        0.0,
        1.0,
    )

    cf = profile.curve_family
    headroom = max(0.0, 0.98 - st.conceptual)
    delta_c = 0.0

    if cf == "exponential":
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod
    elif cf == "power":
        diminishing = (st.exposures + 1.0) ** (-profile.power_alpha)
        delta_c = profile.learning_rate * diminishing * headroom * feedback_q * pre_mod * (1.15 if is_new_day else 0.95)
    elif cf == "s_curve_aha":
        insight_inc = (0.45 + 0.55 * feedback_q) * (0.65 + 0.35 * pre)
        if max_hint_kind == "step" or revealed_solution:
            insight_inc += 0.45
        prev_acc = st.insight_acc
        st.insight_acc += insight_inc
        if prev_acc < profile.aha_threshold <= st.insight_acc:
            delta_c = _clamp(0.32 + 0.12 * pre, 0.22, 0.44) * headroom
        elif st.insight_acc >= profile.aha_threshold:
            delta_c = profile.learning_rate * headroom * feedback_q * pre_mod
        else:
            delta_c = 0.035 * headroom * feedback_q * pre_mod
    elif cf == "step_plateau":
        cap = _PLAT_LEVELS[st.plateau_stage]
        if st.conceptual < cap - 0.02:
            delta_c = min(cap - st.conceptual, profile.learning_rate * (0.28 + max(0.08, cap - st.conceptual)) * feedback_q * pre_mod)
        elif st.plateau_stage < len(_PLAT_LEVELS) - 1 and (is_new_day or demand >= cap - 0.12) and (outcome_correct or st.exposures >= (st.plateau_stage + 1) * 1.8):
            st.plateau_stage += 1
            next_cap = _PLAT_LEVELS[st.plateau_stage]
            delta_c = 0.50 * (next_cap - st.conceptual) * pre_mod
        else:
            delta_c = 0.02 * headroom
    elif cf == "fragile_crammer":
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod * spacing_mult
    elif cf == "slow_durable":
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod * (1.25 if is_new_day else 1.0)
    elif cf == "rusty_savings":
        savings = 1.0 + 2.4 * (st.dormant - st.conceptual) if st.conceptual < st.dormant else 1.0
        delta_c = profile.learning_rate * savings * headroom * feedback_q * pre_mod
    else:
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod

    st.conceptual = _clamp(st.conceptual + delta_c * bank.learning_gain_factor(skill_id), 0.02, 0.98)
    st.exposures += 0.5 + 0.5 * feedback_q
    st.base_conceptual = st.conceptual
    st.base_activation = st.activation
    st.base_at = at
    st.last_updated_at = at


@dataclass
class GeneratedOpportunity:
    """Output of simulating one question presentation."""

    opportunity: dict
    events: list[dict]
    closed_at: datetime
    internal_elapsed_ms: int


class SimulatedLearnerEnvironment:
    """Engine-agnostic simulator converting presentations + trace into realistic learner actions."""

    def __init__(
        self,
        bank: QuestionBank,
        profiles_by_case: dict[str, tuple[LearnerCognitiveProfile, datetime, tuple[str, ...], int]],
    ):
        self.bank = bank
        self.profiles_by_case = profiles_by_case

    def _local_scope_skills(self, skill_id: str, states: dict[str, SkillTrajectoryState]) -> list[str]:
        prereqs = [p for p in self.bank.skill_by_id[skill_id]["prerequisites"] if p in states]
        return [skill_id, *prereqs]

    def _learn_from_example(self, states, profile, skill_id: str, at: datetime) -> None:
        advance_decay(states, profile, at, skill_ids=self._local_scope_skills(skill_id, states))
        state = states[skill_id]
        readiness = prereq_readiness(states, self.bank, skill_id)
        engagement = (0.50 + 0.50 * profile.persistence) * (0.65 + 0.35 * profile.hint_transfer_eff)
        gain = 1.35 * profile.learning_rate * engagement * (0.4 + 0.6 * readiness)
        gain *= self.bank.learning_gain_factor(skill_id)
        state.conceptual += min(gain, 0.9) * (0.98 - state.conceptual)
        state.activation += 0.18 * engagement * (1.0 - state.activation)
        state.misconception *= 1.0 - 0.45 * engagement
        state.base_conceptual, state.base_activation = state.conceptual, state.activation
        state.last_practiced_at = state.last_updated_at = state.base_at = at
        state.has_been_studied = True

    def present_lesson(
        self, case_id: str, session_id: str, lesson_id: str, skill_id: str, started_at: datetime,
        remaining_budget_ms: int, states: dict[str, SkillTrajectoryState], *, source_opportunity_ids: tuple[str, ...],
    ) -> dict | None:
        """Simulate a worked example in a study window. Completion carries no submitted answer."""
        profile, _, _, case_seed = self.profiles_by_case[case_id]
        outcomes = self.bank.learning_outcomes[skill_id]
        rng = random.Random(_stable_seed(case_seed, skill_id, lesson_id))
        duration_ms = int((25_000 + 20_000 * len(outcomes)) * profile.speed_factor * rng.uniform(0.85, 1.15))
        if duration_ms > remaining_budget_ms:
            return None
        closed_at = started_at + timedelta(milliseconds=duration_ms)
        self._learn_from_example(states, profile, skill_id, closed_at)
        return {
            "lesson_id": lesson_id,
            "session_id": session_id,
            "skill_id": skill_id,
            "kind": "worked_example",
            "started_at": fmt_utc(started_at),
            "closed_at": fmt_utc(closed_at),
            "active_ms": duration_ms,
            "source_opportunity_ids": list(source_opportunity_ids),
        }

    def reconstruct_states_at(
        self,
        case_id: str,
        target_at: datetime,
        earlier_opportunities: list[dict],
        earlier_events: list[dict],
        session_kind_by_id: dict[str, str],
        *,
        earlier_lessons: tuple[dict, ...] | list[dict] = (),
    ) -> dict[str, SkillTrajectoryState]:
        """Deterministically replay earlier trace records up to `target_at`."""
        profile, starts_at, course_ids, case_seed = self.profiles_by_case[case_id]
        states = init_skill_states(profile, self.bank, course_ids, starts_at, case_seed)

        evts_by_opp: dict[str, list[dict]] = {}
        for ev in earlier_events:
            evts_by_opp.setdefault(ev["opportunity_id"], []).append(ev)

        timeline = [(parse_utc(o["closed_at"]), 1, o["opportunity_id"], o) for o in earlier_opportunities]
        timeline.extend(
            (parse_utc(lesson["closed_at"]), 0, lesson["lesson_id"], lesson) for lesson in earlier_lessons
        )
        for closed_at, kind, _, opp in sorted(timeline, key=lambda entry: entry[:3]):
            if closed_at > target_at:
                break
            if kind == 0:
                self._learn_from_example(states, profile, opp["skill_id"], closed_at)
                continue
            q = self.bank.question_by_id[opp["question_id"]]
            sid = q["skill_id"]
            advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
            evts = sorted(evts_by_opp.get(opp["opportunity_id"], []), key=lambda e: e["event_index"])
            subs = [e for e in evts if e["kind"] == "submission"]
            hints = [e for e in evts if e["kind"] == "hint"]
            revealed = any(e["kind"] == "solution_reveal" for e in evts)
            max_hk = hints[-1]["hint_kind"] if hints else None
            pre_reveal_subs = []
            for e in evts:
                if e["kind"] == "solution_reveal":
                    break
                if e["kind"] == "submission":
                    pre_reveal_subs.append(e)
            outcome_ok = bool(pre_reveal_subs and pre_reveal_subs[-1]["is_correct"])
            is_assess = session_kind_by_id.get(opp["session_id"], "study") == "assessment" or "lesson_id" in opp
            _apply_learning_step(
                states=states,
                profile=profile,
                bank=self.bank,
                skill_id=sid,
                question=q,
                at=closed_at,
                is_assessment=is_assess,
                outcome_correct=outcome_ok,
                hints_used=len(hints),
                max_hint_kind=max_hk,
                revealed_solution=revealed,
                attempts_count=len(subs),
                had_submission=len(subs) > 0,
            )

        advance_decay(states, profile, target_at)
        return states

    def present_question(
        self,
        case_id: str,
        session_id: str,
        session_kind: str,
        opportunity_id: str,
        question_id: str,
        presented_at: datetime,
        remaining_budget_ms: int,
        earlier_opportunities: list[dict],
        earlier_events: list[dict],
        session_kind_by_id: dict[str, str],
        event_id_prefix: str = "evt",
        assignment_id: str | None = None,
        session_elapsed_ms: int = 0,
        precomputed_states: dict[str, SkillTrajectoryState] | None = None,
        *,
        lesson_id: str | None = None,
        earlier_lessons: tuple[dict, ...] | list[dict] = (),
    ) -> GeneratedOpportunity:
        """Simulate one question presentation cleanly from cognitive state + earlier trace."""
        profile, _, _, case_seed = self.profiles_by_case[case_id]
        q = self.bank.question_by_id[question_id]
        sid = q["skill_id"]

        if precomputed_states is None:
            states = self.reconstruct_states_at(
                case_id, presented_at, earlier_opportunities, earlier_events, session_kind_by_id,
                earlier_lessons=earlier_lessons,
            )
        else:
            states = precomputed_states
            advance_decay(states, profile, presented_at, skill_ids=self._local_scope_skills(sid, states))

        st = states[sid]
        pre = prereq_readiness(states, self.bank, sid)
        demand = _question_demand(q, self.bank)
        rng = random.Random(_stable_seed(case_seed, session_id, opportunity_id, question_id, presented_at.isoformat()))

        unassisted = session_kind == "assessment" or lesson_id is not None
        if self.bank.durable_recall:
            eff_strength = _response_strength(st, profile, pre, unassisted=unassisted)
        else:
            eff_strength = 0.76 * st.conceptual + 0.24 * st.activation
            if pre < 0.55:
                eff_strength *= 0.62 + 0.38 * (pre / 0.55)
            if unassisted:
                eff_strength = _clamp(eff_strength - 0.25 * profile.scaffolding_dependency, 0.02, 0.98)

        fatigue = max(0.0, (session_elapsed_ms / 60000.0 - 25.0) / 45.0) * profile.fatigue_sensitivity
        eff_strength = _clamp(eff_strength - 0.18 * fatigue, 0.02, 0.98)

        gap = demand - eff_strength

        events: list[dict] = []
        cursor = presented_at
        event_idx = 0
        attempt_num = 0
        hints_used = 0
        max_hint_kind: str | None = None
        revealed = False
        tried_wrong_responses: list = []

        def elapsed_ms_now() -> int:
            return int((cursor - presented_at).total_seconds() * 1000)

        def can_spend(ms: int) -> bool:
            return elapsed_ms_now() + ms <= remaining_budget_ms

        def add_hint(kind: str, think_ms: int) -> None:
            nonlocal cursor, event_idx, hints_used, max_hint_kind
            cursor = cursor + timedelta(milliseconds=think_ms)
            event_idx += 1
            hints_used += 1
            max_hint_kind = kind
            events.append({
                "event_id": f"{event_id_prefix}_{opportunity_id}_{event_idx}",
                "opportunity_id": opportunity_id,
                "event_index": event_idx,
                "occurred_at": fmt_utc(cursor),
                "kind": "hint",
                "hint_kind": kind,
            })

        def add_reveal(think_ms: int) -> None:
            nonlocal cursor, event_idx, revealed
            cursor = cursor + timedelta(milliseconds=think_ms)
            event_idx += 1
            revealed = True
            events.append({
                "event_id": f"{event_id_prefix}_{opportunity_id}_{event_idx}",
                "opportunity_id": opportunity_id,
                "event_index": event_idx,
                "occurred_at": fmt_utc(cursor),
                "kind": "solution_reveal",
            })

        def _base_attempt_ms(is_rapid_guess: bool, attempt_k: int) -> int:
            if is_rapid_guess:
                return rng.randint(1400, 4400)
            fmt_base = {"mcq": 18000, "msq": 30000, "numeric": 32000}[q["format"]]
            diff_mult = 0.65 + 0.11 * float(q["difficulty"])
            effort_mult = 0.75 + 0.65 * math.exp(-((gap / 0.25) ** 2)) + (0.25 if gap > 0.1 else 0.0)
            retry_mult = 1.0 if attempt_k == 1 else (0.55 if attempt_k == 2 else 0.42)
            raw_ms = fmt_base * diff_mult * effort_mult * profile.speed_factor * retry_mult * rng.uniform(0.70, 1.38)
            return int(_clamp(raw_ms, 3500, 210000))

        def _prob_correct(attempt_k: int, rapid_guess: bool, post_reveal: bool) -> float:
            if post_reveal:
                return 0.94
            if rapid_guess:
                if q["format"] == "mcq":
                    return 1.0 / len(q["options"])
                if q["format"] == "msq":
                    return 0.0625
                return 0.005
            hint_boost = 0.16 if hints_used == 1 else (0.30 if hints_used >= 2 else 0.0)
            retry_boost = 0.12 * (attempt_k - 1)
            slip = profile.slip_prob * (1.0 if attempt_k == 1 else 0.35)
            p_true = _solve_chance(
                eff_strength + hint_boost + retry_boost, demand, st.misconception if hints_used < 2 else 0.0, slip,
            )

            if q["format"] == "mcq":
                n_left = max(1, len(q["options"]) - len(tried_wrong_responses))
                g_floor = (1.0 / n_left) * (0.85 + 0.30 * eff_strength)
                return _clamp(g_floor + (1.0 - g_floor) * p_true, 0.05, 0.99)
            if q["format"] == "msq":
                return _clamp(0.06 + 0.94 * p_true, 0.05, 0.98)
            return _clamp(p_true, 0.01, 0.99)

        def add_submission(is_rapid_guess: bool, post_reveal: bool, duration_ms: int) -> bool:
            nonlocal cursor, event_idx, attempt_num
            attempt_num += 1
            event_idx += 1
            cursor = cursor + timedelta(milliseconds=duration_ms)
            p_ok = _prob_correct(attempt_num, is_rapid_guess, post_reveal)
            is_ok = rng.random() < p_ok
            if is_ok:
                resp = q["answer"]
            else:
                resp = _make_wrong_response(
                    q,
                    _stable_seed(case_seed, opportunity_id, event_idx, "wrong"),
                    exclude=tried_wrong_responses,
                )
                tried_wrong_responses.append(resp)
            assert grade_response(q, resp) == is_ok

            recorded_ms: int | None = duration_ms
            if session_kind == "study":
                r_tel = rng.random()
                if r_tel < profile.telemetry_missing_prob:
                    recorded_ms = None
                elif r_tel < profile.telemetry_missing_prob + (0.015 if is_rapid_guess else 0.0005):
                    recorded_ms = 0
            elif rng.random() < 0.008:
                recorded_ms = None

            events.append({
                "event_id": f"{event_id_prefix}_{opportunity_id}_{event_idx}",
                "opportunity_id": opportunity_id,
                "event_index": event_idx,
                "occurred_at": fmt_utc(cursor),
                "kind": "submission",
                "attempt_number": attempt_num,
                "response": resp,
                "is_correct": is_ok,
                "active_ms": recorded_ms,
            })
            return is_ok

        unseen_skill = not st.has_been_studied and st.conceptual < 0.28 and (pre < 0.65 or gap > 0.15)
        if unassisted:
            if unseen_skill and rng.random() < (0.55 if st.conceptual < 0.18 else 0.25):
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2500, 7500)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                opp = self._build_opp(
                    opportunity_id, session_id, question_id, presented_at, closed_at, "not_covered",
                    assignment_id, lesson_id,
                )
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            if gap > 0.42 and rng.random() < (0.25 * (1.0 - profile.persistence)):
                close_delay = max(1, min(remaining_budget_ms, rng.randint(4000, 12000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                opp = self._build_opp(
                    opportunity_id, session_id, question_id, presented_at, closed_at, "skipped",
                    assignment_id, lesson_id,
                )
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
        else:
            if not st.has_been_studied and gap > 0.28 and rng.random() < 0.18:
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2500, 6500)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "not_covered", None)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            if gap > 0.44 and rng.random() < (0.28 * (1.0 - profile.persistence)):
                close_delay = max(1, min(remaining_budget_ms, rng.randint(4000, 14000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "skipped", None)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)

        if unassisted:
            rapid = rng.random() < (0.5 * profile.guess_rusher_prob if q["format"] == "mcq" else 0.15 * profile.guess_rusher_prob)
            dur = _base_attempt_ms(rapid, 1)
            if not can_spend(dur):
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2000, 8000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                opp = self._build_opp(
                    opportunity_id, session_id, question_id, presented_at, closed_at, "abandoned",
                    assignment_id, lesson_id,
                )
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            is_ok = add_submission(rapid, False, dur)
            closed_at = cursor
            if precomputed_states is not None:
                advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
                _apply_learning_step(
                    states, profile, self.bank, sid, q, closed_at,
                    is_assessment=True, outcome_correct=is_ok, hints_used=0,
                    max_hint_kind=None, revealed_solution=False, attempts_count=1, had_submission=True,
                )
            opp = self._build_opp(
                opportunity_id, session_id, question_id, presented_at, closed_at, "submitted", assignment_id, lesson_id
            )
            return GeneratedOpportunity(opp, events, closed_at, elapsed_ms_now())

        rapid_first = rng.random() < (profile.guess_rusher_prob * (0.95 if q["format"] != "numeric" else 0.45))

        if not rapid_first and gap > -0.05 and rng.random() < (profile.help_seeking * _clamp(0.45 + gap, 0.25, 0.95)):
            t_think = int(rng.randint(5000, 14000) * profile.speed_factor)
            if can_spend(t_think + 4000):
                add_hint("nudge", t_think)
                if gap > 0.25 and profile.help_seeking > 0.65 and rng.random() < 0.35:
                    t_think2 = int(rng.randint(4000, 10000) * profile.speed_factor)
                    if can_spend(t_think2 + 4000):
                        add_hint("step", t_think2)

        max_attempts = 1 if rapid_first else (3 if q["format"] == "mcq" else 4)
        close_reason = "abandoned"
        outcome_ok = False

        for k in range(1, max_attempts + 1):
            is_rapid = rapid_first and k == 1
            dur = _base_attempt_ms(is_rapid, k)
            if not can_spend(dur):
                if attempt_num > 0:
                    close_reason = "abandoned"
                break

            is_ok = add_submission(is_rapid, False, dur)
            if is_ok:
                outcome_ok = True
                close_reason = "submitted"
                break

            if k == max_attempts:
                if rng.random() < (0.65 if profile.persistence > 0.45 else 0.35):
                    rev_ms = int(rng.randint(2500, 7000) * profile.speed_factor)
                    if can_spend(rev_ms):
                        add_reveal(rev_ms)
                        post_dur = int(rng.randint(4000, 10000) * profile.speed_factor)
                        if rng.random() < 0.42 and can_spend(post_dur):
                            add_submission(False, True, post_dur)
                            close_reason = "submitted"
                        else:
                            close_reason = "abandoned"
                else:
                    close_reason = "abandoned"
                break

            give_up_p = (1.0 - profile.persistence) * (0.45 if k == 1 else 0.72)
            if rapid_first:
                give_up_p = 0.75
            if rng.random() < give_up_p:
                if rng.random() < 0.35 and can_spend(3500):
                    add_reveal(rng.randint(1800, 3500))
                close_reason = "abandoned"
                break

            if hints_used < 2:
                want_hint_p = profile.help_seeking * (0.75 if k == 1 else 0.85) + (0.20 if gap > 0.1 else 0.0)
                if rng.random() < _clamp(want_hint_p, 0.10, 0.92):
                    next_hk = "nudge" if hints_used == 0 else "step"
                    h_ms = int(rng.randint(3500, 9500) * profile.speed_factor)
                    if can_spend(h_ms + 3500):
                        add_hint(next_hk, h_ms)
                elif hints_used == 2 and k >= 2 and rng.random() < 0.30:
                    rev_ms = int(rng.randint(3000, 7000) * profile.speed_factor)
                    if can_spend(rev_ms):
                        add_reveal(rev_ms)
                        close_reason = "abandoned"
                        break

        if attempt_num >= 1 and not outcome_ok and not revealed and close_reason == "abandoned":
            if rng.random() < 0.28:
                close_reason = "submitted"

        if events:
            tail_ms = 0 if close_reason == "submitted" else min(max(0, remaining_budget_ms - elapsed_ms_now()), rng.randint(1000, 4000))
            closed_at = cursor + timedelta(milliseconds=tail_ms)
        else:
            delay_ms = max(1, min(remaining_budget_ms, rng.randint(2500, 8000)))
            closed_at = presented_at + timedelta(milliseconds=delay_ms)

        if precomputed_states is not None:
            advance_decay(states, profile, closed_at, skill_ids=self._local_scope_skills(sid, states))
            _apply_learning_step(
                states, profile, self.bank, sid, q, closed_at,
                is_assessment=False, outcome_correct=outcome_ok, hints_used=hints_used,
                max_hint_kind=max_hint_kind, revealed_solution=revealed,
                attempts_count=attempt_num, had_submission=attempt_num > 0,
            )

        opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, close_reason, None)
        return GeneratedOpportunity(opp, events, closed_at, int((closed_at - presented_at).total_seconds() * 1000))

    @staticmethod
    def _build_opp(
        opportunity_id: str,
        session_id: str,
        question_id: str,
        presented_at: datetime,
        closed_at: datetime,
        close_reason: str,
        assignment_id: str | None,
        lesson_id: str | None = None,
    ) -> dict:
        row = {
            "opportunity_id": opportunity_id,
            "session_id": session_id,
            "question_id": question_id,
            "presented_at": fmt_utc(presented_at),
            "closed_at": fmt_utc(closed_at),
            "close_reason": close_reason,
        }
        if assignment_id is not None:
            row["assignment_id"] = assignment_id
        if lesson_id is not None:
            row["lesson_id"] = lesson_id
        return row
