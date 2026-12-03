"""Independent cognitive learner dynamics and trace-driven interaction simulator.

This module implements:
1. QuestionBank / SkillCatalog loaders and exact response grading.
2. Dual-trace skill state dynamics (conceptual mastery + short-term activation,
   prerequisite readiness, heterogeneous learning curve updates, stretched-exponential decay,
   misconception clearing, and relearning savings).
3. SimulatedLearnerEnvironment: a clean, stateless-friendly trace interface that, given
   (case, question, session, presented_at, earlier_trace), simulates realistic learner
   actions (hints 0..2, retries, active_ms, solution_reveal, close_reason) independently
   of any adaptive engine's internal state.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from experiments.prototype_2.simulated_learner_data.archetypes import LearnerCognitiveProfile


REFERENCE_SCALE_ID = "latent_skill_mastery_prob_0_1"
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
    """Versioned reference catalog and question bank loader."""

    def __init__(self, bank_dir: Path):
        self.bank_dir = Path(bank_dir)
        self.skills_path = self.bank_dir / "skills.json"
        self.questions_path = self.bank_dir / "questions.jsonl"

        self.skills: list[dict] = json.loads(self.skills_path.read_text(encoding="utf-8"))
        self.skill_by_id: dict[str, dict] = {s["skill_id"]: s for s in self.skills}
        self.skills_by_course: dict[str, list[str]] = {}
        for s in self.skills:
            self.skills_by_course.setdefault(s["course_id"], []).append(s["skill_id"])
        for cid in self.skills_by_course:
            self.skills_by_course[cid].sort()

        self.questions: list[dict] = [
            json.loads(line)
            for line in self.questions_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.question_by_id: dict[str, dict] = {q["id"]: q for q in self.questions}

        # Deterministic small family-level idiosyncrasy so different families of the same
        # nominal difficulty exhibit natural variance.
        self.family_jitter: dict[str, float] = {}
        for q in self.questions:
            fam = q["family"]
            if fam not in self.family_jitter:
                h = _stable_seed("fam_jitter", fam)
                self.family_jitter[fam] = ((h % 1000) / 999.0 - 0.5) * 0.07

    def topo_order(self, course_ids: tuple[str, ...] | list[str] | None = None) -> list[str]:
        allowed = set(self.skill_by_id) if course_ids is None else {
            s["skill_id"] for s in self.skills if s["course_id"] in set(course_ids)
        }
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
        # Off-by-one missing or extra option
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
        # Float numeric
        val = float(key)
        if 0.0 <= val <= 1.0:
            # Probability / ratio style distractor (e.g. complement 1-p or slight error)
            cands = [round(1.0 - val, 4), round(_clamp(val + 0.12, 0.01, 0.99), 4), round(_clamp(val * 0.5, 0.01, 0.99), 4)]
        else:
            cands = [round(val * 1.5, 4), round(val * 0.5, 4), round(val + 12.0, 4), round(val - 10.0, 4)]
        for c in cands:
            if abs(c - val) > 1e-3 and c not in excluded:
                return c
        return round(val + rng.uniform(1.5, 9.5), 4)

    raise ValueError(f"Unsupported format: {fmt}")


@dataclass
class SkillTrajectoryState:
    """Mutable cognitive state of one skill during timeline simulation.

    Uses an anchor `(base_conceptual, base_activation, base_at)` set at initialization
    and updated whenever the skill itself experiences a learning/review step, so decay
    over any interval is exact and path-independent regardless of intermediate reads.
    """

    conceptual: float            # current durable understanding at last_updated_at in [0.02, 0.98]
    activation: float            # current short-term working fluency at last_updated_at in [0.0, 1.0]
    base_conceptual: float       # conceptual mastery at base_at
    base_activation: float       # short-term activation at base_at
    base_at: datetime            # timestamp of last initialization or learning step on this skill
    exposures: float             # effective practice exposure units
    spaced_sessions: int         # number of distinct spaced study days practiced
    insight_acc: float           # cumulative insight accumulator for s_curve_aha
    plateau_stage: int           # stage index 0..3 for step_plateau
    dormant: float               # dormant prior level for rusty_returner
    misconception: float         # active misconception strength in [0.0, 1.0]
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
    """Initialize latent cognitive states for all skills in the case's courses."""
    rng = random.Random(case_seed)
    order = bank.topo_order(course_ids)
    gapped = set(profile.gapped_skills)
    states: dict[str, SkillTrajectoryState] = {}

    for sid in order:
        sk = bank.skill_by_id[sid]
        cid = sk["course_id"]
        base = profile.base_aptitude_csx09 if cid == "CSX09" else profile.base_aptitude_csx07
        prereqs = [p for p in sk["prerequisites"] if p in states]

        if sid in gapped:
            c0 = rng.uniform(0.04, 0.13)
        else:
            raw = base + profile.skill_offsets.get(sid, 0.0)
            if prereqs:
                pre_min = min(states[p].conceptual for p in prereqs)
                pre_mean = sum(states[p].conceptual for p in prereqs) / len(prereqs)
                pre_cap = 0.65 * pre_min + 0.35 * pre_mean + 0.22
                raw = min(raw, pre_cap)
            # Slight downward shift for deeper skills without practice yet
            raw -= 0.04 * len(prereqs)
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


def advance_decay(
    states: dict[str, SkillTrajectoryState],
    profile: LearnerCognitiveProfile,
    target_at: datetime,
) -> None:
    """Evaluate exact path-independent dual-trace memory decay at `target_at`."""
    for st in states.values():
        if target_at <= st.base_at:
            st.conceptual = st.base_conceptual
            st.activation = st.base_activation
            st.last_updated_at = target_at
            continue
        dt_s = (target_at - st.base_at).total_seconds()
        dt_h = dt_s / 3600.0
        dt_d = dt_s / 86400.0

        # Fast working-memory activation decay from base_at
        st.activation = st.base_activation * math.exp(-dt_h / max(1.0, profile.act_tau_hours))

        # Consolidated conceptual decay from last practiced anchor (only decays after exposure)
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


def prereq_readiness(
    states: dict[str, SkillTrajectoryState],
    bank: QuestionBank,
    skill_id: str,
) -> float:
    """Compute readiness from prerequisite mastery in [0, 1]."""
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
    """True unaided probability of solving a canonical medium (difficulty=5.5) open item.

    Reported consistently under REFERENCE_SCALE_ID = 'latent_skill_mastery_prob_0_1'.
    """
    st = states[skill_id]
    pre = prereq_readiness(states, bank, skill_id)
    # Effective unaided strength combines durable conceptual schema + smaller activation share
    strength = 0.78 * st.conceptual + 0.22 * st.activation
    if pre < 0.55:
        strength *= 0.65 + 0.35 * (pre / 0.55)
    # Medium canonical open item demand = 0.50; logistic transform with gentle steepness
    p_base = _sigmoid(5.5 * (strength - 0.50))
    if st.misconception > 0.0:
        p_base *= (1.0 - 0.55 * st.misconception)
    p_eff = p_base * (1.0 - 0.4 * profile.slip_prob)
    return _clamp(p_eff, 0.01, 0.99)


def _question_demand(question: dict, bank: QuestionBank) -> float:
    """Normalized cognitive demand in [0.10, 0.96] independent of IRT scaling."""
    diff = float(question["difficulty"])  # 1..10
    base = 0.08 + 0.82 * ((diff - 1.0) / 9.0)
    if question["format"] == "msq":
        base += 0.04
    base += bank.family_jitter.get(question["family"], 0.0)
    return _clamp(base, 0.08, 0.96)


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
    if not had_submission and not revealed_solution:
        # skipped / not_covered without effort does not build mastery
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

    # Corrective feedback helps resolve misconceptions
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

    # Quality of cognitive engagement (productive struggle & retrieval > passive reveal)
    if outcome_correct and hints_used == 0 and not revealed_solution:
        feedback_q = 1.05 + 0.25 * max(0.0, demand - st.conceptual)
    elif outcome_correct and hints_used == 1:
        feedback_q = 0.92 * profile.hint_transfer_eff + 0.15
    elif outcome_correct and hints_used == 2 and not revealed_solution:
        feedback_q = 0.72 * profile.hint_transfer_eff
    elif revealed_solution:
        feedback_q = 0.42
    else:
        # Failed attempt with effort still creates partial encoding / error-correction awareness
        feedback_q = 0.28 + 0.12 * min(attempts_count, 2)

    if is_assessment:
        feedback_q *= 0.45  # testing effect without solution scaffolding

    # Prerequisite bottleneck moderates learning efficiency
    pre_mod = 0.35 + 0.65 * pre
    spacing_mult = profile.spacing_bonus if is_new_day else 1.0

    # Short-term activation spike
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
        # Insight builds from practice + hints + prerequisite readiness
        insight_inc = (0.45 + 0.55 * feedback_q) * (0.65 + 0.35 * pre)
        if max_hint_kind == "step" or revealed_solution:
            insight_inc += 0.45
        prev_acc = st.insight_acc
        st.insight_acc += insight_inc
        if prev_acc < profile.aha_threshold <= st.insight_acc:
            # Threshold breakthrough!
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
        # Low conceptual growth unless spaced on a new day
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod * spacing_mult
    elif cf == "slow_durable":
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod * (1.25 if is_new_day else 1.0)
    elif cf == "rusty_savings":
        if st.conceptual < st.dormant:
            savings = 1.0 + 2.4 * (st.dormant - st.conceptual)
        else:
            savings = 1.0
        delta_c = profile.learning_rate * savings * headroom * feedback_q * pre_mod
    else:
        delta_c = profile.learning_rate * headroom * feedback_q * pre_mod

    st.conceptual = _clamp(st.conceptual + delta_c, 0.02, 0.98)
    st.exposures += 0.5 + 0.5 * feedback_q
    # Update decay anchor to this exact event time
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
    """Engine-agnostic simulator converting a question presentation + earlier trace into learner actions.

    Can be invoked both:
    - Incrementally during full benchmark generation (passing live state or trace)
    - Independently by an external benchmark harness via `present_question(...)` using ONLY
      the case profile, question bank, session metadata, presentation time, and earlier trace.
    """

    def __init__(
        self,
        bank: QuestionBank,
        profiles_by_case: dict[str, tuple[LearnerCognitiveProfile, datetime, tuple[str, ...], int]],
    ):
        self.bank = bank
        # case_id -> (profile, starts_at, course_ids, case_seed)
        self.profiles_by_case = profiles_by_case

    def reconstruct_states_at(
        self,
        case_id: str,
        target_at: datetime,
        earlier_opportunities: list[dict],
        earlier_events: list[dict],
        session_kind_by_id: dict[str, str],
    ) -> dict[str, SkillTrajectoryState]:
        """Deterministically replay earlier trace records up to `target_at`."""
        profile, starts_at, course_ids, case_seed = self.profiles_by_case[case_id]
        states = init_skill_states(profile, self.bank, course_ids, starts_at, case_seed)

        evts_by_opp: dict[str, list[dict]] = {}
        for ev in earlier_events:
            evts_by_opp.setdefault(ev["opportunity_id"], []).append(ev)

        ordered_opps = sorted(
            (o for o in earlier_opportunities if parse_utc(o["closed_at"]) <= target_at),
            key=lambda o: (parse_utc(o["closed_at"]), o["opportunity_id"]),
        )
        for opp in ordered_opps:
            closed_at = parse_utc(opp["closed_at"])
            advance_decay(states, profile, closed_at)
            q = self.bank.question_by_id[opp["question_id"]]
            evts = sorted(evts_by_opp.get(opp["opportunity_id"], []), key=lambda e: e["event_index"])
            subs = [e for e in evts if e["kind"] == "submission"]
            hints = [e for e in evts if e["kind"] == "hint"]
            revealed = any(e["kind"] == "solution_reveal" for e in evts)
            max_hk = hints[-1]["hint_kind"] if hints else None
            # An opportunity counts as solved unaided/scaffolded only if submitted and last sub before reveal is correct
            # (or final submission is correct when no reveal).
            pre_reveal_subs = []
            for e in evts:
                if e["kind"] == "solution_reveal":
                    break
                if e["kind"] == "submission":
                    pre_reveal_subs.append(e)
            outcome_ok = bool(pre_reveal_subs and pre_reveal_subs[-1]["is_correct"])
            is_assess = session_kind_by_id.get(opp["session_id"], "study") == "assessment"
            _apply_learning_step(
                states=states,
                profile=profile,
                bank=self.bank,
                skill_id=q["skill_id"],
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
    ) -> GeneratedOpportunity:
        """Simulate one question presentation cleanly from cognitive state + earlier trace."""
        profile, _, _, case_seed = self.profiles_by_case[case_id]
        if precomputed_states is None:
            states = self.reconstruct_states_at(
                case_id, presented_at, earlier_opportunities, earlier_events, session_kind_by_id
            )
        else:
            states = precomputed_states
            advance_decay(states, profile, presented_at)

        q = self.bank.question_by_id[question_id]
        sid = q["skill_id"]
        st = states[sid]
        pre = prereq_readiness(states, self.bank, sid)
        demand = _question_demand(q, self.bank)
        rng = random.Random(_stable_seed(case_seed, session_id, opportunity_id, question_id, presented_at.isoformat()))

        # Effective ability at moment of presentation
        eff_strength = 0.76 * st.conceptual + 0.24 * st.activation
        if pre < 0.55:
            eff_strength *= 0.62 + 0.38 * (pre / 0.55)

        # In assessment mode, scaffold-dependent learners lose hint safety net
        if session_kind == "assessment":
            eff_strength = _clamp(eff_strength - 0.25 * profile.scaffolding_dependency, 0.02, 0.98)

        # Fatigue degradation in long sessions (>30 min active study)
        fatigue = max(0.0, (session_elapsed_ms / 60000.0 - 25.0) / 45.0) * profile.fatigue_sensitivity
        eff_strength = _clamp(eff_strength - 0.18 * fatigue, 0.02, 0.98)

        gap = demand - eff_strength  # positive means question is harder than current ability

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
            # Struggle near threshold slows solving; high mastery speeds it up
            effort_mult = 0.75 + 0.65 * math.exp(-((gap / 0.25) ** 2)) + (0.25 if gap > 0.1 else 0.0)
            retry_mult = 1.0 if attempt_k == 1 else (0.55 if attempt_k == 2 else 0.42)
            raw_ms = fmt_base * diff_mult * effort_mult * profile.speed_factor * retry_mult * rng.uniform(0.70, 1.38)
            return int(_clamp(raw_ms, 3500, 210000))

        def _prob_correct(attempt_k: int, rapid_guess: bool, post_reveal: bool) -> float:
            if post_reveal:
                return 0.94  # learner just saw worked solution
            if rapid_guess:
                if q["format"] == "mcq":
                    return 1.0 / len(q["options"])
                if q["format"] == "msq":
                    return 0.0625
                return 0.005
            # Hint scaffolding boost inside this opportunity
            hint_boost = 0.0
            if hints_used == 1:
                hint_boost = 0.16
            elif hints_used >= 2:
                hint_boost = 0.30
            # Retry reflection boost (eliminates wrong mental path or wrong MCQ option)
            retry_boost = 0.12 * (attempt_k - 1)
            raw_p = _sigmoid(5.5 * ((eff_strength + hint_boost + retry_boost) - demand))

            # Misconception penalty unless already softened by step hint
            if st.misconception > 0.0 and hints_used < 2:
                raw_p *= (1.0 - 0.60 * st.misconception)

            # Careless slip (stronger on attempt 1, smaller when double-checking on retry)
            slip = profile.slip_prob * (1.0 if attempt_k == 1 else 0.35)
            p_true = raw_p * (1.0 - slip)

            # Format guessing floor (with partial distractor elimination on MCQ)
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
            # Enforce exact grade consistency
            assert grade_response(q, resp) == is_ok

            # Occasional missing (null) or rare measured zero duration on study items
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

        # ------------------------------------------------------------------
        # Decision 1: Immediate not_covered or skip (zero submissions)
        # ------------------------------------------------------------------
        unseen_skill = not st.has_been_studied and st.conceptual < 0.28 and (pre < 0.65 or gap > 0.15)
        if session_kind == "assessment":
            # In baseline / early assessment, unseen intimidating skills may be marked not_covered or skipped
            if unseen_skill and rng.random() < (0.55 if st.conceptual < 0.18 else 0.25):
                close_reason = "not_covered"
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2500, 7500)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at)
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, close_reason, assignment_id)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            if gap > 0.42 and rng.random() < (0.25 * (1.0 - profile.persistence)):
                close_reason = "skipped"
                close_delay = max(1, min(remaining_budget_ms, rng.randint(4000, 12000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at)
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, close_reason, assignment_id)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
        else:
            # Study session: occasional not_covered on brand-new difficult skill or skip when overwhelmed
            if not st.has_been_studied and gap > 0.28 and rng.random() < 0.18:
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2500, 6500)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at)
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "not_covered", None)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            if gap > 0.44 and rng.random() < (0.28 * (1.0 - profile.persistence)):
                close_delay = max(1, min(remaining_budget_ms, rng.randint(4000, 14000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at)
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "skipped", None)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)

        # ------------------------------------------------------------------
        # Decision 2: Assessment session (unaided single attempt, or abandon)
        # ------------------------------------------------------------------
        if session_kind == "assessment":
            rapid = rng.random() < (0.5 * profile.guess_rusher_prob if q["format"] == "mcq" else 0.15 * profile.guess_rusher_prob)
            dur = _base_attempt_ms(rapid, 1)
            if not can_spend(dur):
                # Ran out of assessment window time
                close_delay = max(1, min(remaining_budget_ms, rng.randint(2000, 8000)))
                closed_at = presented_at + timedelta(milliseconds=close_delay)
                if precomputed_states is not None:
                    advance_decay(states, profile, closed_at)
                opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "abandoned", assignment_id)
                return GeneratedOpportunity(opp, events, closed_at, close_delay)
            is_ok = add_submission(rapid, False, dur)
            closed_at = cursor
            if precomputed_states is not None:
                advance_decay(states, profile, closed_at)
                _apply_learning_step(
                    states, profile, self.bank, sid, q, closed_at,
                    is_assessment=True, outcome_correct=is_ok, hints_used=0,
                    max_hint_kind=None, revealed_solution=False, attempts_count=1, had_submission=True,
                )
            opp = self._build_opp(opportunity_id, session_id, question_id, presented_at, closed_at, "submitted", assignment_id)
            return GeneratedOpportunity(opp, events, closed_at, elapsed_ms_now())

        # ------------------------------------------------------------------
        # Decision 3: Study session (pre-attempt hints, retries, mid-retry hints, solution reveal)
        # ------------------------------------------------------------------
        rapid_first = rng.random() < (profile.guess_rusher_prob * (0.95 if q["format"] != "numeric" else 0.45))

        # Pre-attempt hint(s) before first submission
        if not rapid_first and gap > -0.05 and rng.random() < (profile.help_seeking * _clamp(0.45 + gap, 0.25, 0.95)):
            t_think = int(rng.randint(5000, 14000) * profile.speed_factor)
            if can_spend(t_think + 4000):
                add_hint("nudge", t_think)
                # Highly scaffold-reliant learners sometimes also check step hint immediately when very lost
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
                # Budget expired during attempt
                if attempt_num == 0 and hints_used > 0:
                    close_reason = "abandoned"
                elif attempt_num > 0:
                    # Earlier wrong attempt exists; either abandoned before retry
                    close_reason = "abandoned"
                break

            is_ok = add_submission(is_rapid, False, dur)
            if is_ok:
                outcome_ok = True
                close_reason = "submitted"
                break

            # Incorrect attempt k! Decide next step:
            if k == max_attempts:
                # Exhausted retries: solution reveal or abandon
                if rng.random() < (0.65 if profile.persistence > 0.45 else 0.35):
                    rev_ms = int(rng.randint(2500, 7000) * profile.speed_factor)
                    if can_spend(rev_ms):
                        add_reveal(rev_ms)
                        # Sometimes learner enters post-reveal confirmation answer
                        post_dur = int(rng.randint(4000, 10000) * profile.speed_factor)
                        if rng.random() < 0.42 and can_spend(post_dur):
                            add_submission(False, True, post_dur)
                            close_reason = "submitted"
                        else:
                            close_reason = "abandoned"
                else:
                    close_reason = "abandoned"
                break

            # Will learner continue to retry or give up early?
            give_up_p = (1.0 - profile.persistence) * (0.45 if k == 1 else 0.72)
            if rapid_first:
                give_up_p = 0.75
            if rng.random() < give_up_p:
                if rng.random() < 0.35 and can_spend(3500):
                    add_reveal(rng.randint(1800, 3500))
                close_reason = "abandoned"
                break

            # Decide whether to request a hint BETWEEN retries (nudge -> step)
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

        # If loop ended cleanly with close_reason == "abandoned" after >=1 submission, occasionally keep as
        # "submitted" (learner submits wrong final answer without retrying further, ~25% of single-fail exits)
        if attempt_num >= 1 and not outcome_ok and not revealed and close_reason == "abandoned":
            if rng.random() < 0.28:
                close_reason = "submitted"

        # Ensure closed_at >= last event occurred_at and > presented_at without exceeding budget
        if events:
            tail_ms = 0 if close_reason == "submitted" else min(max(0, remaining_budget_ms - elapsed_ms_now()), rng.randint(1000, 4000))
            closed_at = cursor + timedelta(milliseconds=tail_ms)
        else:
            delay_ms = max(1, min(remaining_budget_ms, rng.randint(2500, 8000)))
            closed_at = presented_at + timedelta(milliseconds=delay_ms)

        if precomputed_states is not None:
            advance_decay(states, profile, closed_at)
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
        return row
