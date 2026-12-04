"""Benchmark Prototype_2 IRT+FSRS (baseline & improved) vs Integration engine on the 4x suite."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from random import Random
from statistics import fmean, median
from types import SimpleNamespace

from engine.fsrs import DEFAULT_WEIGHTS, adopt_if_better, fit_pooled
from engine.review import Review
from experiments.prototype_2 import belief, calibrate, item_params, memory
from experiments.prototype_2.benchmark_sim.arms import CLAIM, Integration, IntegrationCode, LabGraph, Prototype2
from experiments.prototype_2.config import Config
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.prototype_2.mastery import PROVEN
from experiments.prototype_2.simulated_learner_suite_4x.generator import _build_cohort
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    QuestionBank,
    SimulatedLearnerEnvironment,
    advance_decay,
    init_skill_states,
    parse_utc,
    reference_mastery_prob,
)
from experiments.prototype_2.tuner import held_out


SUITE_DIR = Path(__file__).resolve().parent
BANK_DIR = SUITE_DIR / "expanded_bank"
RELEASE_DIR = SUITE_DIR / "release"
TRUE_BAR = 0.80
CHECKPOINTS = ("baseline", "interim", "final", "delayed")


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as source:
        yield from map(json.loads, source)


def group(rows, key: str) -> dict:
    out = defaultdict(list)
    for row in rows:
        out[row[key]].append(row)
    return out


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sec(ms: int | None) -> float | None:
    return None if ms is None else ms / 1000.0


class Release4x:
    def __init__(self, release_dir: Path = RELEASE_DIR, *, timeline_dir: Path | None = None) -> None:
        self.manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))
        for fname, meta in self.manifest["files"].items():
            if digest(release_dir / fname) != meta["sha256"]:
                raise ValueError(f"Release file changed: {fname}")
        for fname, meta in self.manifest["reference_files"].items():
            if digest(BANK_DIR / fname) != meta["sha256"]:
                raise ValueError(f"Bank file changed: {fname}")

        scope = release_dir / "skill_scopes.jsonl" if "study_model" in self.manifest else None
        self.bank = QuestionBank(
            BANK_DIR, scope,
            durable_recall=self.manifest.get("study_model", {}).get("recall_model") == "durable_recall_v1",
        )
        self.graph = LabGraph(
            self.bank.skills,
            [
                {k: v for k, v in q.items() if k in {"id", "skill_id", "course_id", "difficulty", "format", "band", "options"}}
                for q in self.bank.questions
                if q["split"] == "practice"
            ],
        )
        counts = self.manifest["counts"]["learners_by_split"]
        learners, profiles, cases = _build_cohort(
            self.bank, counts["development"], counts["evaluation"], self.manifest["generator_seed"]
        )
        self.learners = {row["learner_id"]: row["split"] for row in learners}
        self.cases = {row["case_id"]: row for row in read_jsonl(release_dir / "cases.jsonl")}
        self.entries = group(read_jsonl(release_dir / "course_entries.jsonl"), "case_id")
        by_learner = {p.learner_id: p for p in profiles}
        self.env = SimulatedLearnerEnvironment(
            self.bank,
            {c.case_id: (by_learner[c.learner_id], c.starts_at, c.courses, c.case_seed) for c in cases},
        )
        self.windows = {w["window_id"]: w for w in read_jsonl(release_dir / "availability.jsonl")}
        self.assignments = group(read_jsonl(release_dir / "assessment_assignments.jsonl"), "case_id")
        timeline = timeline_dir or release_dir
        if timeline != release_dir:
            original = json.loads((timeline / "manifest.json").read_text(encoding="utf-8"))
            for name in ("learners.jsonl", "cases.jsonl", "course_entries.jsonl", "availability.jsonl",
                         "assessment_assignments.jsonl", "private_learner_profiles.jsonl"):
                if original["files"][name]["sha256"] != self.manifest["files"][name]["sha256"]:
                    raise ValueError(f"Timeline cannot be reused: {name} differs")
            for name in ("sessions.jsonl", "opportunities.jsonl", "events.jsonl"):
                if digest(timeline / name) != original["files"][name]["sha256"]:
                    raise ValueError(f"Timeline file changed: {name}")
        sessions = {s["session_id"]: s for s in read_jsonl(timeline / "sessions.jsonl")}
        self.study = group((s for s in sessions.values() if s["kind"] == "study"), "case_id")
        self.assessment_offers = {}
        dev_opps = {}
        for o in read_jsonl(timeline / "opportunities.jsonl"):
            s = sessions[o["session_id"]]
            if s["kind"] == "assessment":
                self.assessment_offers[o["assignment_id"]] = o
            elif self.learners[self.cases[s["case_id"]]["learner_id"]] == "development":
                dev_opps[o["opportunity_id"]] = o["question_id"]

        timings = defaultdict(list)
        helped = set()
        for e in read_jsonl(timeline / "events.jsonl"):
            oid = e["opportunity_id"]
            if oid not in dev_opps:
                continue
            if e["kind"] != "submission":
                helped.add(oid)
            elif e["attempt_number"] == 1 and e["active_ms"] and oid not in helped:
                q = self.graph.items[dev_opps[oid]]
                timings[(q["format"], q["band"])].append(sec(e["active_ms"]))
                timings[(q["format"], None)].append(sec(e["active_ms"]))

        self.expected = {
            qid: median(timings.get((q["format"], q["band"])) or timings[(q["format"], None)])
            for qid, q in self.graph.items.items()
        }
        self.timing_summary = {
            f"{fmt}/{band or 'all'}": {"seconds": median(values), "sample": len(values)}
            for (fmt, band), values in timings.items()
        }


class IrtArm4x(Prototype2):
    """Prototype_2 IRT + FSRS arm (supports optional calibrated item b, topic claims, and mastery estimation)."""

    def __init__(self, graph, case, cfg, weights, calibrated_b: dict[str, float] | None = None, use_topic_claims: bool = False):
        super().__init__(graph, {"id": case["case_id"], "course_self_ratings": {}}, cfg, weights, True)
        if calibrated_b:
            self.core.items = item_params.ItemBank(
                2, calibrated_b, self.core.items.seeds, self.core.items.on_missing
            )
            self.core._b_ref.clear()
        self.use_topic_claims = use_topic_claims

    def enter(self, entries):
        for e in entries:
            if e["self_report"] in CLAIM:
                self.context.facts.claims[e["course_id"]] = CLAIM[e["self_report"]]
            if self.use_topic_claims and e.get("topic_self_reports"):
                for l2_id, sr in e["topic_self_reports"].items():
                    if sr in CLAIM:
                        for sid, row in self.graph.skills.items():
                            if row.get("l2_id") == l2_id:
                                self.context.facts.claims[sid] = CLAIM[sr]

    def due_at(self, skill):
        state = self.states.get(skill)
        return state.next_check_at if state else None

    def pick(self, skill, at, excluded):
        candidates = [q for q in self.graph.by_skill[skill] if q not in excluded]
        fresh = [q for q in candidates if q not in self.seen] or candidates
        if not fresh:
            return None
        state = self.states.get(skill) or self.core.new_state(
            self.profile["id"], skill, at, self.context, self.fsrs
        )
        return self.picker._best_question(
            self.profile["id"], state.theta, [(q, self.graph.items[q]["format"]) for q in fresh]
        )[0]

    def grade(self, skill, generated, expected):
        qid = generated.opportunity["question_id"]
        session = generated.opportunity["session_id"]
        hints, reveal, count = [], None, 0
        for e in generated.events:
            at = parse_utc(e["occurred_at"])
            if e["kind"] == "hint":
                hints.append(Hint(at, e["hint_kind"]))
            elif e["kind"] == "solution_reveal":
                reveal = at
            else:
                self.apply_answer(
                    skill,
                    AnswerEvent(
                        e["event_id"],
                        self.profile["id"],
                        qid,
                        e["is_correct"],
                        at,
                        attempt=e["attempt_number"],
                        time_spent_s=sec(e["active_ms"]),
                        expected_time_s=expected,
                        session_id=session,
                        hint_events=tuple(hints),
                        revealed_at=reveal,
                    ),
                )
                count += 1
        if generated.opportunity["close_reason"] == "not_covered":
            self.apply_answer(
                skill,
                AnswerEvent(
                    generated.opportunity["opportunity_id"],
                    self.profile["id"],
                    qid,
                    False,
                    generated.closed_at,
                    expected_time_s=expected,
                    not_covered=True,
                    session_id=session,
                ),
            )
            count += 1
        self.seen.add(qid)
        return count

    def apply_answer(self, skill, event):
        states, logs = self.core.apply(event, self.context, 1.0)
        self.states[skill], = states
        row, = logs
        if row["fsrs_review"]:
            self.history[skill].append(
                Review(event.at, bool(row["y"]), "answer", row["fsrs_grade"], event.event_id)
            )
        return row

    def predict_prob(self, question: dict, at) -> float:
        skill = question["skill_id"]
        state = self.states.get(skill) or self.core.new_state(
            self.profile["id"], skill, at, self.context, self.fsrs
        )
        view = self.core.view(state, at, 1.0)
        item = item_params.item_params(
            question["id"],
            question["difficulty"],
            question["format"],
            len(question["options"] or ()),
            self.cfg,
        )
        # Account for effective uncertainty and forgetting when predicting held-out item
        theta_eff = view.theta - self.cfg.forget_theta_beta * (1.0 - view.recall)
        v_eff = view.var if self.cfg.marginalize_var else 0.0
        return belief.p_right(theta_eff, item.a, item.b, item.c, var=v_eff)

    def predict_skill_mastery(self, skill: str, at) -> float:
        state = self.states.get(skill) or self.core.new_state(
            self.profile["id"], skill, at, self.context, self.fsrs
        )
        return self.core.view(state, at, 1.0).mastery


class LadderArm4x(Integration):
    def __init__(self, graph, case, code, expected):
        super().__init__(
            graph,
            {"id": case["case_id"], "course_self_ratings": {s["course_id"]: "new" for s in graph.skills.values()}},
            code,
        )
        self.start = parse_utc(case["starts_at"])
        self.event_id = 0
        for resources in self.resources.values():
            for r in resources:
                r.minutes = expected[r.id] / 60.0
                r.time_basis = "development_trace_median"

    def enter(self, entries):
        values = {"beginner": 0.25, "intermediate": 0.55, "advanced": 0.85}
        courses = {x["course_id"]: values[x["self_report"]] for x in entries if x["self_report"] in values}
        self.profile.self_declared_skills.update({
            s: courses[row["course_id"]] for s, row in self.graph.skills.items() if row["course_id"] in courses
        })

    def due_at(self, skill):
        day = super().due(skill)
        return self.start + timedelta(days=day) if day is not None else None

    def grade(self, skill, generated, expected):
        submissions = [e for e in generated.events if e["kind"] == "submission"]
        if not submissions or any(e["kind"] == "solution_reveal" for e in generated.events):
            return 0
        hints = sum(e["kind"] == "hint" for e in generated.events)
        times = [sec(e["active_ms"]) for e in submissions if e["active_ms"] is not None]
        elapsed_seconds = sum(times) if times else expected
        self.event_id += 1
        event = self.code.schemas.EvidenceEvent(
            event_id=self.event_id,
            student_id=self.profile.student_id,
            node_id=skill,
            item_id=generated.opportunity["question_id"],
            signal_type="diagnostic_quiz",
            raw_score=100 if submissions[-1]["is_correct"] else 0,
            attempts=len(submissions) + hints,
            time_spent_mins=elapsed_seconds / 60.0,
            expected_time_mins=expected / 60.0,
            timestamp_days=(parse_utc(submissions[-1]["occurred_at"]) - self.start).total_seconds() / 86400.0,
        )
        y, w, _ = self.code.normalize(event)
        self.states[skill] = self.code.kt.update_skill(
            self.code.variant, self._state(skill), y, w, event.item_id, event.timestamp_days, self.code.calib
        )
        return 1

    def predict_skill_mastery(self, skill: str, at) -> float | None:
        st = self._state(skill)
        day = (at - self.start).total_seconds() / 86400.0
        # Evaluate current predicted mastery from KT variant
        decayed = self.code.kt.decay_only(self.code.variant, st, day, self.code.calib) if hasattr(self.code.kt, "decay_only") else st
        return float(getattr(decayed, "mastery", getattr(st, "mastery", 0.5)))


class Episode4x:
    def __init__(self, release: Release4x, case_id: str, arm, review_cap: int):
        self.release, self.case_id, self.arm = release, case_id, arm
        self.review_cap = review_cap
        self.learner_id = release.cases[case_id]["learner_id"]
        self.profile, self.start, courses, seed = release.env.profiles_by_case[case_id]
        self.states = init_skill_states(self.profile, release.bank, courses, self.start, seed)
        self.skills = release.graph.skills
        self.order = {s: hashlib.sha256(f"{case_id}/{s}".encode()).digest() for s in self.states}
        self.entries = sorted(release.entries[case_id], key=lambda e: e["entered_at"])
        self.active = set()
        self.attempts, self.presentations, self.study_ms = Counter(), Counter(), Counter()
        self.formats, self.counts, self.weeks = Counter(), Counter(), Counter()
        self.first_proven, self.assessment, self.checkpoints = {}, {}, {}
        self.mastery_errors = defaultdict(list)
        self.pred_losses = []
        self.total_budget_ms = 0

    def enter_courses(self, at):
        new_entries = []
        while self.entries and parse_utc(self.entries[0]["entered_at"]) <= at:
            new_entries.append(self.entries.pop(0))
        if new_entries:
            self.arm.enter(new_entries)
            self.active.update(e["course_id"] for e in new_entries)

    def select(self, at, used, reviewed, week):
        candidates = [s for s in self.states if self.skills[s]["course_id"] in self.active]
        due = []
        if self.weeks[week] < self.review_cap:
            for s in candidates:
                if s not in reviewed and (next_at := self.arm.due_at(s)) is not None and next_at <= at:
                    due.append((next_at, self.order[s], s))
        queue = [(s, True) for _, _, s in sorted(due)]
        queue.extend(
            (s, False)
            for s in sorted(candidates, key=lambda s: (self.presentations[s], self.order[s]))
            if not self.arm.proven(s) and s not in reviewed
        )
        for s, review in queue:
            qid = self.arm.pick(s, at, used)
            if qid:
                return s, qid, review
        return None

    def study_offer(self, session, at, remaining_ms, used, reviewed, week):
        """An opportunity to use a shared activity policy before asking the engine for its pick."""
        return self.select(at, used, reviewed, week), at, None

    def after_study_answer(self, skill, generated):
        """Hook for benchmarks that need to observe the grade and measure evidence at first proof."""

    def before_study_answer(self, skill, reference):
        """Hook for observing the evaluator's skill estimate immediately before a question."""

    def study(self, session):
        window = self.release.windows[session["window_id"]]
        start = cursor = parse_utc(session["started_at"])
        end = min(parse_utc(window["closes_at"]), start + timedelta(milliseconds=window["available_ms"]))
        self.counts["study_sessions"] += 1
        self.total_budget_ms += int((end - start).total_seconds() * 1000)
        week = (start - self.start).days // 7
        used, reviewed = set(), set()
        for position in range(1, len(self.release.graph.items) + 1):
            remaining = int((end - cursor).total_seconds() * 1000)
            if remaining < 20_000:
                break
            self.enter_courses(cursor)
            offer, cursor, lesson_id = self.study_offer(session, cursor, remaining, used, reviewed, week)
            if offer is None:
                break
            remaining = int((end - cursor).total_seconds() * 1000)
            skill, qid, review = offer
            advance_decay(self.states, self.profile, cursor, skill_ids=[skill, *self.skills[skill]["prerequisites"]])
            truth_before = reference_mastery_prob(self.states, self.profile, self.release.bank, skill)
            self.before_study_answer(skill, truth_before)
            gen = self.release.env.present_question(
                self.case_id,
                session["session_id"],
                "study",
                f"{session['session_id']}_ad_{position:03}",
                qid,
                cursor,
                remaining,
                [],
                [],
                {},
                assignment_id=None,
                session_elapsed_ms=int((cursor - start).total_seconds() * 1000),
                precomputed_states=self.states,
                lesson_id=lesson_id,
            )
            self.counts["presentations"] += 1
            self.counts["due_presentations"] += review
            self.counts[gen.opportunity["close_reason"]] += 1
            self.presentations[skill] += 1
            self.formats[self.release.graph.items[qid]["format"]] += 1
            for e in gen.events:
                if e["kind"] == "submission":
                    self.attempts[skill] += 1
                    self.counts["submissions"] += 1
                    self.counts["retries"] += e["attempt_number"] > 1
                    self.counts["correct_submissions"] += e["is_correct"]
                    self.counts["missing_duration"] += e["active_ms"] is None
                else:
                    self.counts[e["kind"]] += 1
            elapsed = int(round((gen.closed_at - cursor).total_seconds() * 1000))
            self.study_ms[skill] += elapsed
            self.counts["engine_events"] += self.arm.grade(skill, gen, self.release.expected[qid])
            self.after_study_answer(skill, gen)
            if self.arm.proven(skill) and skill not in self.first_proven:
                self.first_proven[skill] = {
                    "truth": truth_before,
                    "presentations": self.presentations[skill],
                    "attempts": self.attempts[skill],
                    "study_ms": self.study_ms[skill],
                    "day": (gen.closed_at - self.start).total_seconds() / 86400.0,
                }
            used.add(qid)
            if review:
                self.weeks[week] += 1
                reviewed.add(skill)
            cursor = gen.closed_at + timedelta(seconds=3)
        assert sum(self.study_ms.values()) <= self.total_budget_ms

    def assess(self, rows):
        kind = rows[0]["checkpoint_kind"]
        opens = parse_utc(rows[0]["opens_at"])
        closes = parse_utc(rows[0]["closes_at"])
        self.enter_courses(opens)
        advance_decay(self.states, self.profile, opens)
        truth = {s: reference_mastery_prob(self.states, self.profile, self.release.bank, s) for s in self.states}
        known = {s for s, p in truth.items() if p >= TRUE_BAR and self.skills[s]["course_id"] in self.active}
        proven = {s for s in truth if self.arm.proven(s)}
        self.checkpoints[kind] = {"known": len(known), "proven": len(proven), "genuine": len(known & proven)}

        if kind in ("interim", "final", "delayed") and hasattr(self.arm, "predict_skill_mastery"):
            for s in self.active_skills():
                est = self.arm.predict_skill_mastery(s, opens)
                if est is not None:
                    self.mastery_errors[kind].append(abs(est - truth[s]))

        assessment_states = {s: copy(st) for s, st in self.states.items()}
        first_at = cursor = None
        for assignment in rows:
            aid, qid = assignment["assignment_id"], assignment["question_id"]
            original = self.release.assessment_offers.get(aid)
            status, correct = "never_opened", None
            q = self.release.bank.question_by_id[qid]
            if original:
                scheduled = parse_utc(original["presented_at"])
                first_at = first_at or scheduled
                at = max(scheduled, cursor) if cursor else scheduled
                remaining = int((closes - at).total_seconds() * 1000)
                if remaining > 0:
                    gen = self.release.env.present_question(
                        self.case_id,
                        original["session_id"],
                        "assessment",
                        original["opportunity_id"],
                        qid,
                        at,
                        remaining,
                        [],
                        [],
                        {},
                        assignment_id=aid,
                        session_elapsed_ms=int((at - first_at).total_seconds() * 1000),
                        precomputed_states=assessment_states,
                    )
                    status = gen.opportunity["close_reason"]
                    sub = [e for e in gen.events if e["kind"] == "submission"]
                    correct = sub[0]["is_correct"] if sub else None
                    if correct is not None and hasattr(self.arm, "predict_prob"):
                        p_hat = min(max(self.arm.predict_prob(q, at), 1e-6), 1 - 1e-6)
                        y = 1.0 if correct else 0.0
                        ll = -(y * math.log(p_hat) + (1.0 - y) * math.log(1.0 - p_hat))
                        brier = (p_hat - y) ** 2
                        self.pred_losses.append((ll, brier))
                    cursor = gen.closed_at + timedelta(seconds=3)
            self.assessment[aid] = {
                "kind": kind,
                "question_id": qid,
                "course_id": q["course_id"],
                "band": q["band"],
                "format": q["format"],
                "status": status,
                "correct": correct,
            }

    def active_skills(self):
        return [s for s in self.states if self.skills[s]["course_id"] in self.active]

    def run(self):
        timeline = [(s["started_at"], "study", s) for s in self.release.study[self.case_id]]
        for rows in group(self.release.assignments[self.case_id], "checkpoint_id").values():
            timeline.append((rows[0]["opens_at"], "assessment", rows))
        timeline.sort(key=lambda entry: entry[0])
        for _, kind, payload in timeline:
            if kind == "study":
                self.study(payload)
            else:
                self.assess(payload)
        return {
            "case_id": self.case_id,
            "learner_id": self.learner_id,
            "archetype": self.profile.archetype,
            "counts": dict(self.counts),
            "formats": dict(self.formats),
            "study_ms": sum(self.study_ms.values()),
            "budget_ms": self.total_budget_ms,
            "assessment": self.assessment,
            "first_proven": self.first_proven,
            "checkpoints": self.checkpoints,
            "mastery_mae": {k: fmean(v) for k, v in self.mastery_errors.items() if v},
            "pred_logloss": fmean(x[0] for x in self.pred_losses) if self.pred_losses else None,
            "pred_brier": fmean(x[1] for x in self.pred_losses) if self.pred_losses else None,
        }


# Global worker state for multiprocessing
_G_RELEASE: Release4x | None = None
_G_CODE: IntegrationCode | None = None
_G_CAP: int = 8


def _init_worker(integration_root: str | None) -> None:
    global _G_RELEASE, _G_CODE, _G_CAP
    _G_RELEASE = Release4x()
    if integration_root:
        _G_CODE = IntegrationCode(Path(integration_root))
        _G_CAP = _G_CODE.settings.REVIEW_CAP_PER_WEEK


def _run_case_worker(args: tuple[str, str, Config | None, tuple | None, dict | None, bool, int]) -> dict:
    arm_kind, cid, cfg, weights, calibrated_b, use_topic_claims, cap = args
    assert _G_RELEASE is not None
    case = _G_RELEASE.cases[cid]
    if arm_kind == "integration":
        assert _G_CODE is not None
        arm = LadderArm4x(_G_RELEASE.graph, case, _G_CODE, _G_RELEASE.expected)
    else:
        arm = IrtArm4x(_G_RELEASE.graph, case, cfg, weights, calibrated_b=calibrated_b, use_topic_claims=use_topic_claims)
    return Episode4x(_G_RELEASE, cid, arm, cap).run()


def fit_fsrs_on_dev(release: Release4x, cfg: Config, dev_ids: list[str], cap: int, workers: int = 12) -> dict:
    tasks = [("irt", cid, cfg, DEFAULT_WEIGHTS, None, False, cap) for cid in dev_ids]
    fit, val = [], []
    # Run sequentially or via small helper preserving review history
    for cid in dev_ids:
        arm = IrtArm4x(release.graph, release.cases[cid], cfg, DEFAULT_WEIGHTS)
        Episode4x(release, cid, arm, cap).run()
        dest = val if held_out(release.cases[cid]["learner_id"], cfg.tune_held_out_share) else fit
        dest.extend(arm.history.values())
    counts = {"fit": sum(map(len, fit)), "validation": sum(map(len, val))}
    base = {"active": DEFAULT_WEIGHTS, "reviews": counts, "minimum": cfg.tune_min_reviews}
    if sum(counts.values()) < cfg.tune_min_reviews or not all(counts.values()):
        return {**base, "action": "skipped"}
    fitted = fit_pooled(fit)
    guard = adopt_if_better(fitted["weights"], val)
    return {
        **base,
        "candidate": fitted["weights"],
        "guard": guard,
        "active": fitted["weights"] if guard["adopt"] else DEFAULT_WEIGHTS,
        "action": "adopted" if guard["adopt"] else "kept",
    }


def ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def assess_summary(items: list[dict]) -> dict:
    counts = Counter(a["status"] for a in items)
    answered = counts["submitted"]
    correct = sum(a["correct"] is True for a in items)
    return {
        "assigned": len(items),
        "attempted": answered,
        "correct": correct,
        "accuracy": ratio(correct, answered),
        "correct_per_assigned": ratio(correct, len(items)),
        "status": dict(counts),
    }


def summarize_arm(rows: list[dict]) -> dict:
    counts, formats = Counter(), Counter()
    for r in rows:
        counts.update(r["counts"])
        formats.update(r["formats"])
    proofs = [p for row in rows for p in row["first_proven"].values()]
    genuine = [p for p in proofs if p["truth"] >= TRUE_BAR]
    false = len(proofs) - len(genuine)
    assessments = [a for r in rows for a in r["assessment"].values()]
    study_minutes = sum(r["study_ms"] for r in rows) / 60_000.0
    maes = {
        k: fmean(r["mastery_mae"][k] for r in rows if k in r["mastery_mae"])
        for k in ("interim", "final", "delayed")
        if any(k in r["mastery_mae"] for r in rows)
    }
    ll_vals = [r["pred_logloss"] for r in rows if r["pred_logloss"] is not None]
    br_vals = [r["pred_brier"] for r in rows if r["pred_brier"] is not None]
    return {
        "cases": len(rows),
        "learners": len({r["learner_id"] for r in rows}),
        "assessment": {k: assess_summary([a for a in assessments if a["kind"] == k]) for k in CHECKPOINTS},
        "proofs": {
            "first": len(proofs),
            "genuine": len(genuine),
            "false": false,
            "false_rate": ratio(false, len(proofs)),
            "attempts_per_genuine": fmean(p["attempts"] for p in genuine) if genuine else None,
            "presentations_per_genuine": fmean(p["presentations"] for p in genuine) if genuine else None,
            "minutes_per_genuine": fmean(p["study_ms"] for p in genuine) / 60_000.0 if genuine else None,
            "days_per_genuine": fmean(p["day"] for p in genuine) if genuine else None,
        },
        "checkpoint_proof": {
            k: {key: sum(r["checkpoints"][k][key] for r in rows if k in r["checkpoints"]) for key in ("known", "proven", "genuine")}
            for k in CHECKPOINTS
        },
        "mastery_mae": maes,
        "heldout_logloss": fmean(ll_vals) if ll_vals else None,
        "heldout_brier": fmean(br_vals) if br_vals else None,
        "effort": {
            "study_minutes_per_case": study_minutes / len(rows),
            "presentations_per_case": counts["presentations"] / len(rows),
            "submissions_per_case": counts["submissions"] / len(rows),
            "due_presentations_per_case": counts["due_presentations"] / len(rows),
        },
    }


def paired_delta(left: list[dict], right: list[dict], kind: str) -> dict:
    pairs = defaultdict(list)
    for a, b in zip(left, right, strict=True):
        for aid, item in a["assessment"].items():
            if item["kind"] == kind:
                av, bv = item["correct"], b["assessment"][aid]["correct"]
                pairs[a["learner_id"]].append((int(av is True) - int(bv is True), av is not None and bv is not None))
    rng = Random(2741)
    out = {}
    for key, both in (("all_assigned", False), ("both_attempted", True)):
        pool = []
        for items in pairs.values():
            vals = [v for v, p in items if p or not both]
            pool.append((sum(vals), len(vals)))
        total = sum(n for _, n in pool)
        point = ratio(sum(v for v, _ in pool), total)
        draws = sorted(
            sum(v for v, _ in s) / sum(n for _, n in s)
            for s in (rng.choices(pool, k=len(pool)) for _ in range(1000))
            if sum(n for _, n in s) > 0
        )
        out[key] = {"delta": point, "n": total, "ci95": [draws[int(p * (len(draws) - 1))] for p in (0.025, 0.975)] if draws else None}
    return out


def run_arms_parallel(
    case_ids: list[str],
    arm_specs: dict[str, tuple],
    integration_root: Path,
    workers: int = 12,
) -> dict[str, list[dict]]:
    results: dict[str, list[dict]] = {name: [] for name in arm_specs}
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(str(integration_root),)) as pool:
        for name, spec in arm_specs.items():
            tasks = [(spec[0], cid, *spec[1:]) for cid in case_ids]
            results[name] = list(pool.map(_run_case_worker, tasks, chunksize=8))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration-root", type=Path, default=Path("/tmp/funda-new-sim-integration"))
    parser.add_argument("--tuned-config", type=Path, default=RELEASE_DIR / "tuned_irt_config.json")
    parser.add_argument("--out", type=Path, default=SUITE_DIR / "release" / "benchmark_final_evaluation.json")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--split", choices=("evaluation", "development", "smoke"), default="evaluation")
    args = parser.parse_args()

    release = Release4x()
    cfg = Config()
    code = IntegrationCode(args.integration_root)
    cap = code.settings.REVIEW_CAP_PER_WEEK

    partitions = group(release.cases.values(), "learner_id")
    cases = {
        split: [c["case_id"] for lid, part in partitions.items() if release.learners[lid] == split for c in part]
        for split in ("development", "evaluation")
    }
    if args.split == "smoke":
        dev_ids = cases["development"][:12]
        eval_ids = cases["evaluation"][:12]
    else:
        dev_ids = cases["development"]
        eval_ids = cases[args.split]

    print(f"Fitting baseline FSRS on {len(dev_ids)} dev cases...", flush=True)
    pretune_cfg = replace(
        cfg,
        process_noise=0.045,
        max_step=2.0,
        forget_kappa=1.0,
        forget_theta_beta=0.0,
        marginalize_var=False,
        desired_retention=0.90,
        lcb_z=0.674,
        proven_bar=0.80,
        proven_min_items=2,
    )
    fsrs = fit_fsrs_on_dev(release, pretune_cfg, dev_ids, cap)
    print(f"FSRS action: {fsrs['action']}, reviews={fsrs['reviews']}", flush=True)

    arm_specs: dict[str, tuple] = {
        "prototype2_pretune_baseline": ("irt", pretune_cfg, fsrs["active"], None, False, cap),
        "prototype2_coldstart_tuned": ("irt", cfg, DEFAULT_WEIGHTS, None, False, cap),
        "integration_ladder": ("integration", None, None, None, False, cap),
    }

    if args.tuned_config.exists():
        tuned = json.loads(args.tuned_config.read_text(encoding="utf-8"))
        imp_cfg = Config.from_json(tuned["config"])
        imp_weights = tuple(tuned["fsrs_weights"])
        imp_cal_b = tuned["calibrated_b"]
        imp_use_top = bool(tuned.get("use_topic_claims", True))
        arm_specs["prototype2_improved"] = ("irt", imp_cfg, imp_weights, imp_cal_b, imp_use_top, cap)
        print(f"Loaded improved config ({tuned['best_candidate']}) from {args.tuned_config}", flush=True)

    print(f"Running {len(eval_ids)} {args.split} cases across {len(arm_specs)} arms...", flush=True)
    raw_rows = run_arms_parallel(eval_ids, arm_specs, args.integration_root, workers=args.workers)

    paired = {
        "coldstart_tuned_minus_integration": {
            k: paired_delta(raw_rows["prototype2_coldstart_tuned"], raw_rows["integration_ladder"], k)
            for k in CHECKPOINTS
        },
        "coldstart_tuned_minus_pretune_baseline": {
            k: paired_delta(raw_rows["prototype2_coldstart_tuned"], raw_rows["prototype2_pretune_baseline"], k)
            for k in CHECKPOINTS
        },
        "pretune_baseline_minus_integration": {
            k: paired_delta(raw_rows["prototype2_pretune_baseline"], raw_rows["integration_ladder"], k)
            for k in CHECKPOINTS
        },
    }
    if "prototype2_improved" in raw_rows:
        paired["improved_irt_minus_integration"] = {
            k: paired_delta(raw_rows["prototype2_improved"], raw_rows["integration_ladder"], k)
            for k in CHECKPOINTS
        }
        paired["improved_irt_minus_pretune_baseline"] = {
            k: paired_delta(raw_rows["prototype2_improved"], raw_rows["prototype2_pretune_baseline"], k)
            for k in CHECKPOINTS
        }
        paired["improved_irt_minus_coldstart_tuned"] = {
            k: paired_delta(raw_rows["prototype2_improved"], raw_rows["prototype2_coldstart_tuned"], k)
            for k in CHECKPOINTS
        }

    report = {
        "split": args.split,
        "cases_evaluated": len(eval_ids),
        "review_cap_per_week": cap,
        "fsrs_development": fsrs,
        "arms": {k: summarize_arm(v) for k, v in raw_rows.items()},
        "paired_deltas": paired,
    }
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["arms"], indent=2))
    print("Paired deltas:")
    print(json.dumps(report["paired_deltas"], indent=2))


if __name__ == "__main__":
    main()
