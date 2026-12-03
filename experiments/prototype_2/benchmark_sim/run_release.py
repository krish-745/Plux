"""Compare the existing mastery engines against the independent learner release."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from copy import copy
from datetime import timedelta
from pathlib import Path
from random import Random
from statistics import fmean, median

from engine.fsrs import DEFAULT_WEIGHTS, adopt_if_better, fit_pooled
from engine.review import Review
from experiments.prototype_2.config import Config
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.prototype_2.simulated_learner_data.generator import _build_cohort
from experiments.prototype_2.simulated_learner_data.learner_model import (
    QuestionBank, SimulatedLearnerEnvironment, advance_decay, init_skill_states,
    parse_utc, reference_mastery_prob,
)
from experiments.prototype_2.tuner import held_out

from .arms import CLAIM, Integration, IntegrationCode, LabGraph, Prototype2

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "simulated_learner_data" / "release"
BANK = ROOT / "benchmark_bank"
TRUE_BAR = 0.80
CHECKPOINTS = ("baseline", "interim", "final", "delayed")


def read_jsonl(path):
    with path.open() as source:
        yield from map(json.loads, source)


def group(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[row[key]].append(row)
    return out


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sec(milliseconds):
    return None if milliseconds is None else milliseconds / 1000


class Release:
    def __init__(self):
        self.manifest = json.loads((RELEASE / "manifest.json").read_text())
        for path, meta in self.manifest["files"].items():
            if digest(RELEASE / path) != meta["sha256"]:
                raise ValueError(f"Release file changed: {path}")
        for path, meta in self.manifest["reference_files"].items():
            if digest(BANK / path) != meta["sha256"]:
                raise ValueError(f"Bank file changed: {path}")
        self.bank = QuestionBank(BANK)
        self.graph = LabGraph(self.bank.skills, [
            {k: v for k, v in q.items() if k in {"id", "skill_id", "course_id", "difficulty", "format", "band", "options"}}
            for q in self.bank.questions if q["split"] == "practice"
        ])
        counts = self.manifest["counts"]["learners_by_split"]
        learners, profiles, cases = _build_cohort(
            self.bank, counts["development"], counts["evaluation"], self.manifest["generator_seed"],
        )
        assert learners == list(read_jsonl(RELEASE / "learners.jsonl"))
        assert [p.to_json() for p in profiles] == list(read_jsonl(RELEASE / "private_learner_profiles.jsonl"))
        self.learners = {row["learner_id"]: row["split"] for row in learners}
        self.cases = {row["case_id"]: row for row in read_jsonl(RELEASE / "cases.jsonl")}
        self.entries = group(read_jsonl(RELEASE / "course_entries.jsonl"), "case_id")
        by_learner = {p.learner_id: p for p in profiles}
        for c in cases:
            released = self.cases[c.case_id]
            assert c.learner_id == released["learner_id"]
            assert c.starts_at == parse_utc(released["starts_at"]) and c.ends_at == parse_utc(released["ends_at"])
            assert set(c.courses) == {e["course_id"] for e in self.entries[c.case_id]}
        self.env = SimulatedLearnerEnvironment(self.bank, {
            c.case_id: (by_learner[c.learner_id], c.starts_at, c.courses, c.case_seed) for c in cases
        })
        self.windows = {w["window_id"]: w for w in read_jsonl(RELEASE / "availability.jsonl")}
        self.assignments = group(read_jsonl(RELEASE / "assessment_assignments.jsonl"), "case_id")
        sessions = {s["session_id"]: s for s in read_jsonl(RELEASE / "sessions.jsonl")}
        self.study = group((s for s in sessions.values() if s["kind"] == "study"), "case_id")
        self.assessment_offers = {}
        dev_opps = {}
        for o in read_jsonl(RELEASE / "opportunities.jsonl"):
            s = sessions[o["session_id"]]
            if s["kind"] == "assessment":
                self.assessment_offers[o["assignment_id"]] = o
            elif self.learners[self.cases[s["case_id"]]["learner_id"]] == "development":
                dev_opps[o["opportunity_id"]] = o["question_id"]
        # The bank has no expected-time field. Use medians of positive, unassisted first submissions from development.
        timings = defaultdict(list)
        helped = set()
        for e in read_jsonl(RELEASE / "events.jsonl"):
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


class IrtArm(Prototype2):
    def __init__(self, graph, case, cfg, weights):
        super().__init__(graph, {"id": case["case_id"], "course_self_ratings": {}}, cfg, weights, True)

    def enter(self, entries):
        self.context.facts.claims.update({e["course_id"]: CLAIM[e["self_report"]]
                                          for e in entries if e["self_report"] in CLAIM})

    def due_at(self, skill):
        state = self.states.get(skill)
        return state.next_check_at if state else None

    def pick(self, skill, at, excluded):
        candidates = [q for q in self.graph.by_skill[skill] if q not in excluded]
        fresh = [q for q in candidates if q not in self.seen] or candidates
        if not fresh:
            return None
        state = self.states.get(skill) or self.core.new_state(
            self.profile["id"], skill, at, self.context, self.fsrs,
        )
        return self.picker._best_question(
            self.profile["id"], state.theta, [(q, self.graph.items[q]["format"]) for q in fresh],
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
                self.apply_answer(skill, AnswerEvent(
                    e["event_id"], self.profile["id"], qid, e["is_correct"], at,
                    attempt=e["attempt_number"], time_spent_s=sec(e["active_ms"]), expected_time_s=expected,
                    session_id=session, hint_events=tuple(hints), revealed_at=reveal,
                ))
                count += 1
        if generated.opportunity["close_reason"] == "not_covered":
            self.apply_answer(skill, AnswerEvent(
                generated.opportunity["opportunity_id"], self.profile["id"], qid, False, generated.closed_at,
                expected_time_s=expected, not_covered=True, session_id=session,
            ))
            count += 1
        self.seen.add(qid)
        return count

    def apply_answer(self, skill, event):
        states, logs = self.core.apply(event, self.context, 1.0)
        self.states[skill], = states
        row, = logs
        if row["fsrs_review"]:
            self.history[skill].append(Review(
                event.at, bool(row["y"]), "answer", row["fsrs_grade"], event.event_id,
            ))
        return row


class LadderArm(Integration):
    def __init__(self, graph, case, code, expected):
        super().__init__(graph, {"id": case["case_id"], "course_self_ratings": {
            s["course_id"]: "new" for s in graph.skills.values()
        }}, code)
        self.start = parse_utc(case["starts_at"])
        self.event_id = 0
        for resources in self.resources.values():
            for r in resources:
                r.minutes = expected[r.id] / 60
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
            event_id=self.event_id, student_id=self.profile.student_id, node_id=skill,
            item_id=generated.opportunity["question_id"], signal_type="diagnostic_quiz",
            raw_score=100 if submissions[-1]["is_correct"] else 0,
            attempts=len(submissions) + hints, time_spent_mins=elapsed_seconds / 60,
            expected_time_mins=expected / 60,
            timestamp_days=(parse_utc(submissions[-1]["occurred_at"]) - self.start).total_seconds() / 86400,
        )
        y, w, _ = self.code.normalize(event)
        self.states[skill] = self.code.kt.update_skill(
            self.code.variant, self._state(skill), y, w, event.item_id, event.timestamp_days, self.code.calib,
        )
        return 1


class Episode:
    def __init__(self, release, case_id, arm, review_cap):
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
        self.total_budget_ms = 0

    def enter_courses(self, at):
        new_entries = []
        while self.entries and parse_utc(self.entries[0]["entered_at"]) <= at:
            new_entries.append(self.entries.pop(0))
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
            (s, False) for s in sorted(candidates, key=lambda s: (self.presentations[s], self.order[s]))
            if not self.arm.proven(s) and s not in reviewed
        )
        for s, review in queue:
            qid = self.arm.pick(s, at, used)
            if qid:
                return s, qid, review
        return None

    def study_steps(self, session):
        """Yield before each presentation so a pair can stop without either seeing an extra question."""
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
            offer = self.select(cursor, used, reviewed, week)
            if offer is None:
                break
            yield offer
            skill, qid, review = offer
            advance_decay(self.states, self.profile, cursor)
            truth_before = reference_mastery_prob(self.states, self.profile, self.release.bank, skill)
            gen = self.present(
                session["session_id"], "study", f"{session['session_id']}_adaptive_{position:03}",
                qid, cursor, remaining, start, self.states,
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
            if self.arm.proven(skill) and skill not in self.first_proven:
                self.first_proven[skill] = {
                    "truth": truth_before, "presentations": self.presentations[skill],
                    "attempts": self.attempts[skill], "study_ms": self.study_ms[skill],
                    "day": (gen.closed_at - self.start).total_seconds() / 86400,
                }
            used.add(qid)
            if review:
                self.weeks[week] += 1
                reviewed.add(skill)
            cursor = gen.closed_at + timedelta(seconds=3)
        assert sum(self.study_ms.values()) <= self.total_budget_ms

    def study(self, session):
        for _ in self.study_steps(session):
            pass

    def present(self, session, kind, oid, qid, at, remaining, start, states, assignment=None):
        return self.release.env.present_question(
            self.case_id, session, kind, oid, qid, at, remaining, [], [], {},
            assignment_id=assignment, session_elapsed_ms=int((at - start).total_seconds() * 1000),
            precomputed_states=states,
        )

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
        # Assessment gets a copy of the learner state and never feeds engine or subsequent study.
        assessment_states = {s: copy(st) for s, st in self.states.items()}
        first_at = cursor = None
        for assignment in rows:
            aid, qid = assignment["assignment_id"], assignment["question_id"]
            original = self.release.assessment_offers.get(aid)
            status, correct = "never_opened", None
            if original:
                scheduled = parse_utc(original["presented_at"])
                first_at = first_at or scheduled
                at = max(scheduled, cursor) if cursor else scheduled
                remaining = int((closes - at).total_seconds() * 1000)
                if remaining > 0:
                    gen = self.present(
                        original["session_id"], "assessment", original["opportunity_id"], qid,
                        at, remaining, first_at, assessment_states, aid,
                    )
                    status = gen.opportunity["close_reason"]
                    sub = [e for e in gen.events if e["kind"] == "submission"]
                    assert len(gen.events) == len(sub) <= 1
                    correct = sub[0]["is_correct"] if sub else None
                    cursor = gen.closed_at + timedelta(seconds=3)
            q = self.release.bank.question_by_id[qid]
            self.assessment[aid] = {
                "kind": kind, "question_id": qid, "course_id": q["course_id"], "band": q["band"],
                "format": q["format"], "status": status, "correct": correct,
            }

    def timeline(self):
        timeline = [(s["started_at"], "study", s) for s in self.release.study[self.case_id]]
        for rows in group(self.release.assignments[self.case_id], "checkpoint_id").values():
            timeline.append((rows[0]["opens_at"], "assessment", rows))
        return sorted(timeline, key=lambda entry: entry[0])

    def run(self):
        for _, kind, payload in self.timeline():
            if kind == "study":
                self.study(payload)
            else:
                self.assess(payload)
        return self.result()

    def result(self):
        return {
            "case_id": self.case_id, "learner_id": self.learner_id,
            "archetype": self.profile.archetype, "counts": dict(self.counts), "formats": dict(self.formats),
            "study_ms": sum(self.study_ms.values()), "budget_ms": self.total_budget_ms,
            "assessment": self.assessment, "first_proven": self.first_proven, "checkpoints": self.checkpoints,
        }


def run_matched(episodes):
    pair = tuple(episodes.values())
    for _, kind, payload in pair[0].timeline():
        if kind == "assessment":
            for episode in pair:
                episode.assess(payload)
            continue
        steps = [episode.study_steps(payload) for episode in pair]
        while True:
            ready = [next(arm, None) for arm in steps]
            if not all(ready):
                break
        for arm in steps:
            arm.close()
        assert pair[0].counts["presentations"] == pair[1].counts["presentations"]
    return {key: episode.result() for key, episode in episodes.items()}


def fsrs_weights(release, cfg, dev_ids, review_cap):
    fit, validation = [], []
    for cid in dev_ids:
        episode = Episode(release, cid, IrtArm(release.graph, release.cases[cid], cfg, DEFAULT_WEIGHTS), review_cap)
        episode.run()
        dest = validation if held_out(episode.learner_id, cfg.tune_held_out_share) else fit
        dest.extend(episode.arm.history.values())
    counts = {"fit": sum(map(len, fit)), "validation": sum(map(len, validation))}
    print(f"Development FSRS reviews: {counts}", flush=True)
    base = {"active": DEFAULT_WEIGHTS, "reviews": counts, "minimum": cfg.tune_min_reviews}
    if sum(counts.values()) < cfg.tune_min_reviews or not all(counts.values()):
        return {**base, "action": "skipped"}
    fitted = fit_pooled(fit)
    guard = adopt_if_better(fitted["weights"], validation)
    return {**base, "candidate": fitted["weights"], "guard": guard, "bounds": fitted["edge"],
            "active": fitted["weights"] if guard["adopt"] else DEFAULT_WEIGHTS,
            "action": "adopted" if guard["adopt"] else "kept"}


def ratio(a, b):
    return a / b if b else None


def assess_summary(items):
    counts = Counter(a["status"] for a in items)
    answered = counts["submitted"]
    correct = sum(a["correct"] is True for a in items)
    return {"assigned": len(items), "attempted": answered, "correct": correct,
            "accuracy": ratio(correct, answered), "correct_per_assigned": ratio(correct, len(items)),
            "status": counts}


def summarize(rows):
    counts, formats = Counter(), Counter()
    for r in rows:
        counts.update(r["counts"])
        formats.update(r["formats"])
    proofs = [p for row in rows for p in row["first_proven"].values()]
    genuine = [p for p in proofs if p["truth"] >= TRUE_BAR]
    false = len(proofs) - len(genuine)
    assessments = [a for r in rows for a in r["assessment"].values()]
    study_minutes = sum(r["study_ms"] for r in rows) / 60_000
    return {
        "cases": len(rows), "learners": len({r["learner_id"] for r in rows}),
        "assessment": {k: assess_summary([a for a in assessments if a["kind"] == k]) for k in CHECKPOINTS},
        "final_delayed_slices": {
            k: {dim: {value: assess_summary([a for a in assessments if a["kind"] == k and a[dim] == value])
                      for value in sorted({a[dim] for a in assessments})}
                for dim in ("course_id", "format", "band")}
            for k in ("final", "delayed")
        },
        "proofs": {"first": len(proofs), "genuine": len(genuine), "false": false,
                   "false_rate": ratio(false, len(proofs)),
                   "attempts_per_genuine": fmean(p["attempts"] for p in genuine) if genuine else None,
                   "presentations_per_genuine": fmean(p["presentations"] for p in genuine) if genuine else None,
                   "minutes_on_skill_per_genuine": fmean(p["study_ms"] for p in genuine) / 60_000 if genuine else None,
                   "days_per_genuine": fmean(p["day"] for p in genuine) if genuine else None,
                   "reached_by_attempt_limit": {
                       str(n): {"genuine": sum(p["attempts"] <= n and p["truth"] >= TRUE_BAR for p in proofs),
                                "false": sum(p["attempts"] <= n and p["truth"] < TRUE_BAR for p in proofs)}
                       for n in (5, 10, 15, 20, 25, 30)
                   }},
        "checkpoint_proof": {k: {key: sum(r["checkpoints"][k][key] for r in rows)
                                 for key in ("known", "proven", "genuine")} for k in CHECKPOINTS},
        "effort": {"study_minutes_per_case": study_minutes / len(rows),
                   "budget_minutes_per_case": fmean(r["budget_ms"] for r in rows) / 60_000,
                   "presentations_per_case": counts["presentations"] / len(rows),
                   "submissions_per_case": counts["submissions"] / len(rows),
                   "due_presentations_per_case": counts["due_presentations"] / len(rows),
                   "counts": counts, "formats": formats},
    }


def paired_accuracy(left, right, kind):
    pairs = defaultdict(list)
    for a, b in zip(left, right, strict=True):
        assert a["case_id"] == b["case_id"] and a["assessment"].keys() == b["assessment"].keys()
        for aid, item in a["assessment"].items():
            if item["kind"] == kind:
                av, bv = item["correct"], b["assessment"][aid]["correct"]
                pairs[a["learner_id"]].append((int(av is True) - int(bv is True), av is not None and bv is not None))
    rng = Random(2741)
    intervals = {}
    for key, both in (("all_assigned", False), ("both_attempted", True)):
        pool = []
        for items in pairs.values():
            values = [v for v, pair in items if pair or not both]
            pool.append((sum(values), len(values)))
        total = sum(n for _, n in pool)
        point = ratio(sum(v for v, _ in pool), total)
        draws = []
        for _ in range(2000):
            sample = rng.choices(pool, k=len(pool))
            n = sum(n for _, n in sample)
            if n:
                draws.append(sum(v for v, _ in sample) / n)
        draws.sort()
        intervals[key] = {"delta": point, "n": total,
                          "ci95": [draws[int(p * (len(draws) - 1))] for p in (.025, .975)] if draws else None}
    return intervals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--match-presentations", action="store_true")
    args = parser.parse_args()
    release, cfg = Release(), Config()
    code = IntegrationCode(args.integration_root)
    cap = code.settings.REVIEW_CAP_PER_WEEK
    partitions = group(release.cases.values(), "learner_id")
    cases = {split: [c["case_id"] for lid, part in partitions.items() if release.learners[lid] == split for c in part]
             for split in ("development", "evaluation")}
    if args.smoke:
        cases = {split: ids[:2] for split, ids in cases.items()}
    fsrs = fsrs_weights(release, cfg, cases["development"], cap)
    rows = {"irt_fsrs": [], "integration_ladder": []}
    for i, cid in enumerate(cases["evaluation"], 1):
        case = release.cases[cid]
        arms = {"irt_fsrs": IrtArm(release.graph, case, cfg, fsrs["active"]),
                "integration_ladder": LadderArm(release.graph, case, code, release.expected)}
        episodes = {key: Episode(release, cid, arm, cap) for key, arm in arms.items()}
        results = run_matched(episodes) if args.match_presentations else {
            key: episode.run() for key, episode in episodes.items()
        }
        for key, result in results.items():
            rows[key].append(result)
        if i % 12 == 0 or i == len(cases["evaluation"]):
            print(f"Evaluated {i}/{len(cases['evaluation'])} case pairs", flush=True)
    for a, b in zip(*rows.values(), strict=True):
        assert a["budget_ms"] == b["budget_ms"]
        assert {k: v for k, v in a["assessment"].items() if v["kind"] == "baseline"} == {
            k: v for k, v in b["assessment"].items() if v["kind"] == "baseline"
        }
    report = {
        "smoke": args.smoke, "study_mode": "matched_presentations" if args.match_presentations else "same_windows",
        "release_manifest_sha256": digest(RELEASE / "manifest.json"),
        "runner_sha256": digest(Path(__file__)), "prototype2_source_sha256": {
            name: digest(ROOT / name) for name in (
                "config.py", "engine.py", "belief.py", "prior.py", "evidence.py", "mastery.py", "memory.py",
                "diagnostic.py", "item_params.py"
            )
        },
        "simulator_source_sha256": {
            name: digest(ROOT / "simulated_learner_data" / name)
            for name in ("archetypes.py", "generator.py", "learner_model.py")
        },
        "integration_commit": (args.integration_root / "commit.txt").read_text().strip(),
        "prototype2_config": cfg.to_json(), "integration_preset": "d017", "review_cap_per_week": cap,
        "timings_from_development": release.timing_summary, "fsrs_development": fsrs,
        "simulated_proof_truth_threshold": TRUE_BAR,
        "arms": {key: summarize(v) for key, v in rows.items()},
        "irt_minus_integration_paired": {
            k: paired_accuracy(rows["irt_fsrs"], rows["integration_ladder"], k) for k in CHECKPOINTS
        },
        "cases": {key: [{**r, "assessment": {k: assess_summary([a for a in r["assessment"].values() if a["kind"] == k])
                                            for k in CHECKPOINTS}} for r in v] for key, v in rows.items()},
    }
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
