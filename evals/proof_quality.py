"""Measure first-proof accuracy on a D019 replay with development profiles.

T144 comparison output is written even when the protocol is incomplete.
A comparison exits 2 if any candidate is INCOMPLETE or NOT_BUILT and exits 0 when all
candidate decisions are defined (PASS or FAIL). Raw shard output has no verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from collections import Counter, defaultdict, deque
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import yaml

from evals import proof_quality_t144 as t144
from evals.proof_quality_trace import write_trace_sidecar
from evals.metamorphic.run import (
    _clone_student,
    _drop_student,
    _ensure_student_loaded,
    build_world,
    discover_dev_students,
)
from evals.sim.model import Item
from experiments.prototype_1_3.real_run import ACTIVITY_SIGNAL, DAYS_PER_WEEK, difficulty_of
from experiments.prototype_1_3.realdata import leaf_truth

ROOT = Path(__file__).resolve().parents[1]
SIMULATORS = t144.SIMULATORS
TRUE_MASTERY_BAR = t144.TRUE_MASTERY_BAR
FALSE_PROVEN_LIMIT = t144.FALSE_PROVEN_LIMIT
DEVELOPMENT_SIZE = t144.DEVELOPMENT_SIZE
SEEDS = t144.SEEDS
WEEKS = t144.WEEKS
HALF_REPEAT_ARM = t144.HALF_REPEAT_ARM


def make_student(w, truth, seed, simulator):
    # Reuse both historical T020 answer models with e12's seeded leaf projection.
    from experiments.t020.loop import make_sim

    misconceptions = truth["sim"]["misconceptions"]
    leaf_misconceptions = {}
    for card, count in misconceptions.items():
        for leaf in w.c2l.get(card, ()):
            leaf_misconceptions[leaf] = max(count, leaf_misconceptions.get(leaf, 0))
    leaf_hidden = {
        **truth,
        "mastery": leaf_truth(truth, w.c2l, sorted(w.kg.micro), seed),
        "sim": {**truth["sim"], "misconceptions": leaf_misconceptions},
    }
    return make_sim(leaf_hidden, seed, "planner-leaves", simulator)


class ShadowProofs:
    """Replay the live shadow's grading projection and unit transition on the same events."""

    def __init__(self, engine, student):
        self.engine = engine
        self.student = student
        units = engine.kg.units(engine.cfg.practice_units).values()
        self.units = {unit.id: unit.members for unit in units}
        self.states = {}
        self.seen = set()
        self.checks = Counter()
        self.first = {}

    def record(self, live):
        from prototype.api import kg_read
        from prototype.api.engine2 import mastery, shadow
        from prototype.api.engine2.evidence import AnswerEvent

        question = kg_read.question_id(live.item_id)
        event = AnswerEvent(
            f"proof-eval:{live.student_id}:{live.event_id}", live.student_id, question, live.raw_score >= 50,
            shadow.live_at(live.timestamp_days), hints=live.attempts - 1, time_spent_s=live.time_spent_mins * 60,
            expected_time_s=live.expected_time_mins * 60, source=self.engine.kg.source(question),
            first_attempt=question not in self.seen,
        )
        inputs = self.engine.core.unit_inputs(event)
        updates = self.engine.core.apply_units(event, inputs, self.states.get, scale=1.0)
        if updates:
            self.seen.add(question)
        for state, row in updates:
            unit = state.skill_id
            self.states[unit] = state
            if live.signal_type == "diagnostic_quiz" and row["weight"] > 0:
                self.checks[unit] += 1
            if state.status == mastery.PROVEN and unit not in self.first:
                members = self.units[unit]
                mastery_values = [
                    self.student.effective(member, live.timestamp_days)
                    for member in members if member in self.student.mastery
                ]
                truth = sum(mastery_values) / len(members) if len(mastery_values) == len(members) else None
                self.first[unit] = (truth, self.checks[unit])

    def result(self):
        classified = [(truth, checks) for truth, checks in self.first.values() if truth is not None]
        return {
            "proofs": len(classified),
            "false_proofs": sum(truth < TRUE_MASTERY_BAR for truth, _ in classified),
            "checks_on_proven_topics": sum(checks for _, checks in classified),
            "unscored_proofs": len(self.first) - len(classified),
        }


def proof_counts(first):
    return {
        "proofs": len(first),
        "false_proofs": sum(truth < TRUE_MASTERY_BAR for truth, _ in first.values()),
        "checks_on_proven_topics": sum(checks for _, checks in first.values()),
    }


class HalfRepeatProofs:
    """Score the baseline's persisted events without changing its state or next plan."""

    def __init__(self, store):
        self.store = store
        self.states = {}
        self.seen = set()
        self.first = {}
        self.weighted_repeats = 0

    def record(self, event, initial, truth, checks):
        from experiments.prototype_1_3 import settings
        from prototype.api.kg_read import question_id

        question = question_id(event.item_id) if event.item_id else None
        repeat = bool(event.proof and event.proof.eligible and question in self.seen)
        self.weighted_repeats += repeat
        if question:
            self.seen.add(question)
        previous = self.states.get(event.node_id, initial)
        # The same transition handles misses and passes, eligibility and the review ladder.
        weight = patch.object(settings, "ELO_K", settings.ELO_K / 2) if repeat else nullcontext()
        with weight:
            current = self.store._apply(previous, event, self.store.calib)
        self.states[event.node_id] = current
        if not previous.proficiency_demonstrated and current.proficiency_demonstrated:
            self.first.setdefault(event.node_id, (truth, checks))

    def result(self):
        return {**proof_counts(self.first), "weighted_repeats": self.weighted_repeats}


class FirstProofs:
    """Observe persisted evidence in order and count a topic's first proof once."""

    def __init__(self, store, compare_repeat_weight=False, *, compare_t144=False, trace_records=None):
        self.append = store.append_event
        self.answers = deque()
        self.checks = Counter()
        self.first = {}
        self.events = 0
        self.eligible = 0
        self.persisted = []
        self.candidate = HalfRepeatProofs(store) if compare_repeat_weight or compare_t144 else None
        self.gates = t144.ShadowGates() if compare_t144 else None
        self.confident = t144.ConfidentProofs(store) if compare_t144 else None
        self.attempted, self.eligible_topics = set(), set()
        self.expected_pool_items = 0
        self.trace = hashlib.sha256() if compare_t144 else None
        self.trace_records = trace_records
        if trace_records is not None:
            trace_records.append({"type": "calibration", "calibration": store.calib.model_dump(mode="json")})

    def record(self, event):
        item_id, truth_at_transition = self.answers.popleft()
        if event.item_id != item_id:
            raise ValueError(f"Evidence order changed: expected {item_id}, received {event.item_id}")
        recorded, previous, current = self.append(event)
        self.persisted.append(recorded)
        self.events += 1
        if recorded.signal_type == "diagnostic_quiz":
            self.checks[recorded.node_id] += 1
        self.eligible += bool(recorded.proof and recorded.proof.eligible)
        first_reference_proof = (
            not previous.proficiency_demonstrated and current.proficiency_demonstrated
            and recorded.node_id not in self.first
        )
        if first_reference_proof:
            self.first[recorded.node_id] = (truth_at_transition, self.checks[recorded.node_id])
        if self.candidate is not None:
            self.candidate.record(recorded, previous, truth_at_transition, self.checks[recorded.node_id])
        if self.gates is not None:
            self.attempted.add(recorded.node_id)
            if recorded.proof is None:
                raise ValueError("T144 practice answer is missing persisted proof eligibility.")
            if recorded.proof.eligible:
                self.eligible_topics.add(recorded.node_id)
            self.gates.record(recorded, current, truth_at_transition, self.checks[recorded.node_id])
            self.confident.record(recorded, truth_at_transition, self.checks[recorded.node_id])
            trace_row = (
                recorded.node_id, recorded.item_id, recorded.signal_type, recorded.timestamp_days,
                recorded.raw_score, recorded.attempts, recorded.time_spent_mins, recorded.expected_time_mins,
                recorded.proof.model_dump(), truth_at_transition,
            )
            self.trace.update((json.dumps(("answer", trace_row), sort_keys=True) + "\n").encode())
            if self.trace_records is not None:
                self.trace_records.append({
                    "type": "answer",
                    "event": recorded.model_dump(mode="json", exclude={"student_id", "event_id"}),
                    "simulated_mastery": truth_at_transition,
                    "diagnostic_checks": self.checks[recorded.node_id],
                    "d019_proven": bool(current.proficiency_demonstrated),
                    "d019_first_proof": first_reference_proof,
                })
        return recorded, previous, current

    def result(self):
        return {
            "events": self.events,
            "eligible_evidence": self.eligible,
            **proof_counts(self.first),
        }

    def t144_result(self):
        return {
            "arms": t144.score_first_proofs(self.attempted, self.eligible_topics, {
                t144.REFERENCE: self.first,
                HALF_REPEAT_ARM: self.candidate.first,
                t144.CONFIDENT_ELO: self.confident.first,
                **self.gates.first,
            }),
            "expected_pool_items": self.expected_pool_items,
            "submitted_pool_items": self.events,
            "trace_sha256": self.trace.hexdigest(),
        }

    def record_pool(self, graded):
        if self.trace is not None:
            ids = [row["item"]["id"] for row in graded]
            self.expected_pool_items += len(ids)
            self.trace.update((json.dumps(("pool", ids)) + "\n").encode())
            if self.trace_records is not None:
                self.trace_records.append({"type": "pool", "item_ids": ids})


def graded_block(w, sid, block, student, observer):
    from prototype.api import kg_read

    topic = block["micro"]
    now = w.clock(sid)
    graded, truth_after, seen = [], [], set()
    for item in block["items"]:
        if item["activity"] not in ACTIVITY_SIGNAL:
            continue
        question = kg_read.question_id(item["id"])
        key = kg_read.key_for(question)
        if question in seen or not (key and key[0].gradable):
            continue
        seen.add(question)
        day = now + 0.01 * (len(graded) + 1)
        difficulty = difficulty_of(question)
        attempt = student.answer(Item(question, topic, difficulty), day)
        truth_after.append((student.mastery[topic], student.last_day[topic]))
        observer.answers.append((item["id"], student.effective(topic, day)))
        graded.append({
            "item": item,
            "correct": attempt.correct,
            "attempts": 1 + int(attempt.hinted),
            "minutes": float(item["minutes"]),
        })
    return graded, truth_after


class MissingReplayPlan(RuntimeError):
    """The world has no issued plan for this particular T144 replay."""


def _latest_replay_plan(w, learner):
    try:
        return w.latest(learner)[1]
    except KeyError as error:
        if error.args != (learner,):
            raise
        raise MissingReplayPlan("T144 replay has no saved plan") from error


def replay(w, engine2, sid, truth, seed, simulator, weeks, *, compare_repeat_weight=False, compare_t144=False,
           trace_records=None):
    from experiments.prototype_1_3 import verify

    learner = _clone_student(w, sid, "proofeval")
    try:
        student = make_student(w, truth, seed, simulator)
        observer = FirstProofs(w.store, compare_repeat_weight, compare_t144=compare_t144,
                               trace_records=trace_records)
        shadow = None if compare_repeat_weight or compare_t144 else ShadowProofs(engine2, student)
        invalid = 0
        # The cloned plan was issued at the source learner's clock.
        issued_states = w.states(learner)
        with patch.object(w.store, "append_event", observer.record):
            for _ in range(weeks):
                # As in e12, the answers for each week come from the plan issued at its start.
                plan = _latest_replay_plan(w, learner) if compare_t144 else w.latest(learner)[1]
                for block in plan["week"]["blocks"]:
                    graded, truth_after = graded_block(w, learner, block, student, observer)
                    observer.record_pool(graded)
                    if graded:
                        result = w.submit_block(learner, block["micro"], graded)
                        if observer.answers:
                            raise ValueError("The backend dropped simulated evidence")
                        if result.get("invalid"):
                            invalid += 1
                        elif result["changed"]:
                            # Keep the state actually used for the saved plan. Clock-only
                            # advances and rejected replans can change the current beliefs.
                            issued_states = w.store.planning_states(learner)
                        # A week-ending snapshot can conceal an intermediate proof. Feed each event to the
                        # shadow in persisted order, with truth as of that event rather than after the block.
                        if shadow is not None:
                            for event, truth_at_answer in zip(observer.persisted, truth_after, strict=True):
                                student.mastery[block["micro"]], student.last_day[block["micro"]] = truth_at_answer
                                shadow.record(event)
                        observer.persisted.clear()
                w.advance(learner, DAYS_PER_WEEK)
        plan = _latest_replay_plan(w, learner) if compare_t144 else w.latest(learner)[1]
        violations = verify.verify_plan(plan, w.profile(learner), w.kg, issued_states, w.buddy.rules)
        verification = {"invalid_plans": invalid, "final_verifier_violations": violations}
        if compare_t144:
            return {**observer.t144_result(), **verification}
        current = observer.result()
        other = {"d": shadow.result()} if shadow is not None else {
            HALF_REPEAT_ARM: {
                "events": current["events"], "eligible_evidence": current["eligible_evidence"],
                **observer.candidate.result(),
            },
        }
        return {"arms": {"c": current, **other}, **verification}
    finally:
        _drop_student(w, learner)


def dev_rows(w, engine2, profiles, seeds, weeks, *, compare_repeat_weight=False, registration=None,
             fixture_hashes=None, trace_dir=None):
    from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
    from experiments.prototype_1_3.orchestrator import PlanInvalid

    for sid, path in profiles:
        payload = t144.visible_fixture_bytes(path) if registration is not None else path.read_bytes()
        if registration is not None:
            visible_sha = hashlib.sha256(payload).hexdigest()
            if visible_sha != fixture_hashes[sid]:
                raise ValueError(f"T144 visible fixture changed before replay: {sid}")
        visible = yaml.safe_load(payload)
        hidden_path = path.parent.parent / "hidden" / f"{sid}.yaml"
        truth = yaml.safe_load(hidden_path.read_text(encoding="utf-8"))
        try:
            _ensure_student_loaded(w, sid, visible)
            reason = None
        except (PlanInvalid, PlanningTimeout, RulesInfeasible) as error:
            reason = str(error)
        for seed in seeds:
            for simulator in SIMULATORS:
                row = {"student": sid, "seed": seed, "simulator": simulator, "weeks": weeks}
                if compare_repeat_weight:
                    row["compare_repeat_weight"] = True
                if registration is not None:
                    row.update(registration)
                    row["visible_fixture_sha256"] = visible_sha
                records = [] if trace_dir is not None else None
                if reason is not None:
                    row["blocked"] = reason
                else:
                    try:
                        row.update(replay(w, engine2, sid, truth, seed, simulator, weeks,
                                          compare_repeat_weight=compare_repeat_weight,
                                          compare_t144=registration is not None, trace_records=records))
                    except MissingReplayPlan as error:
                        row["blocked"] = str(error)
                if trace_dir is not None:
                    row.update(write_trace_sidecar(trace_dir, row, records))
                yield row


def _group_metrics(group, arm, *, paired):
    counts = Counter(dict.fromkeys(
        ("events", "eligible_evidence", "proofs", "false_proofs", "checks_on_proven_topics", "unscored_proofs"),
        0,
    ))
    scored = [row for row in group if "blocked" not in row] if paired else group
    for row in scored:
        counts.update(row.get("arms", {}).get(arm, {}))
    proofs = counts["proofs"]
    rate = counts["false_proofs"] / proofs if proofs else None
    return {
        **counts,
        "replays": len(group),
        **({"scored_replays": len(scored)} if paired else {}),
        "blocked": sum("blocked" in row for row in group),
        "rejected_plans": sum(row.get("invalid_plans", 0) for row in group),
        "final_plans_with_verifier_findings": sum(bool(row.get("final_verifier_violations")) for row in group),
        "false_proven_rate": rate,
        "checks_per_proof": counts["checks_on_proven_topics"] / proofs if proofs else None,
    }


def _verdict(complete, results):
    if not complete:
        return "incomplete"
    rates = [(row["arm"], row["false_proven_rate"]) for row in results if row["false_proven_rate"] is not None]
    if any(rate > FALSE_PROVEN_LIMIT or (arm == "c" and rate == FALSE_PROVEN_LIMIT) for arm, rate in rates):
        return "fail"
    if any(
        row["false_proven_rate"] is None or row["blocked"] or row["unscored_proofs"]
        for row in results
    ):
        return "inconclusive"
    return "pass"


def summarize(rows):
    if any(row.get("protocol") == "T144" for row in rows):
        return t144.comparison_bundle(rows, dict(discover_dev_students()))
    groups = defaultdict(list)
    seen = set()
    weeks = {row["weeks"] for row in rows}
    if len(weeks) != 1:
        raise ValueError("Reports must come from a single replay horizon and contain at least one row.")
    modes = {row.get("compare_repeat_weight", False) for row in rows}
    if len(modes) != 1:
        raise ValueError("Use outputs from one replay mode per report.")
    paired = modes.pop()
    arms = ("c", HALF_REPEAT_ARM) if paired else ("c", "d")
    for row in rows:
        identity = row["simulator"], row["seed"], row["student"]
        if identity in seen:
            raise ValueError(f"Duplicate replay: {identity}")
        if paired and "blocked" not in row:
            scores = row.get("arms")
            missing = [
                arm for arm in arms
                if not isinstance(scores, dict) or not isinstance(scores.get(arm), dict)
            ]
            if missing:
                raise ValueError(f"Paired replay {identity} is missing arm scores: {', '.join(missing)}")
        seen.add(identity)
        groups[identity[:2]].append(row)
    results = [
        {"simulator": simulator, "seed": seed, "arm": arm, **_group_metrics(group, arm, paired=paired)}
        for (simulator, seed), group in sorted(groups.items())
        for arm in arms
    ]
    pooled = [
        {
            "simulator": simulator, "arm": arm,
            **_group_metrics([row for row in rows if row["simulator"] == simulator], arm, paired=paired),
        }
        for simulator in SIMULATORS
        for arm in arms
    ]
    profile_ids = set(dict(discover_dev_students()))
    full_horizon_and_cohort = weeks == {WEEKS} and len(profile_ids) == DEVELOPMENT_SIZE
    complete = (
        full_horizon_and_cohort
        and seen == {(variant, seed, sid) for variant in SIMULATORS for seed in SEEDS for sid in profile_ids}
    )
    if paired:
        seed_zero_pairs = {(variant, sid) for variant, seed, sid in seen if seed == 0}
        expected_seed_zero_pairs = {(variant, sid) for variant in SIMULATORS for sid in profile_ids}
        complete_seed_zero_coverage = full_horizon_and_cohort and seed_zero_pairs == expected_seed_zero_pairs
        for row in [*results, *pooled]:
            row["genuine_proofs"] = row["proofs"] - row["false_proofs"]
        return {
            "split": "development", "weeks": weeks.pop(),
            "observed_profiles": len({row["student"] for row in rows}),
            "development_profiles": len(profile_ids),
            "complete_development_protocol": complete,
            "complete_seed_zero_paired_coverage": complete_seed_zero_coverage,
            "observed_seed_zero_pairs": len(seed_zero_pairs),
            "truth_threshold": TRUE_MASTERY_BAR,
            "checks_per_proof_scope": "submitted diagnostics before the first proof of each scored topic",
            "plans_issued_by": "current D019",
            "proof_rules": {"c": "current D019", HALF_REPEAT_ARM: "D019 with half Elo step for eligible repeats"},
            "groups": results, "pooled_by_simulator": pooled,
        }
    return {
        "split": "development",
        "weeks": weeks.pop(),
        "complete_development_protocol": complete,
        "development_accuracy_verdict": _verdict(complete, results),
        "checks_per_proof_scope": {
            "c": "submitted diagnostics before first proof of each scored topic",
            "d": "diagnostics with positive evidence weight before first proof of each scored unit",
        },
        "proof_rules": {"c": "trusted_fast_elo", "d": "engine2 unit shadow"},
        "shadow_truth": "mean simulated mastery over all mapped unit members, at first proof",
        "true_mastery_bar": TRUE_MASTERY_BAR,
        "false_proven_limit": FALSE_PROVEN_LIMIT,
        "groups": results,
        "pooled_by_simulator": pooled,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--students", nargs="+", help="Development profile IDs or a count of sorted profiles.")
    parser.add_argument("--seeds", nargs="+", default=SEEDS, type=int)
    parser.add_argument("--weeks", default=WEEKS, type=int)
    parser.add_argument("--shard", nargs=2, default=(0, 1), type=int, metavar=("INDEX", "COUNT"))
    parser.add_argument("--report", type=Path, nargs="+", help="Summarize replay JSONL from one or more shards.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--compare-repeat-weight", action="store_true",
                       help="Score persisted answers with half repeat Elo weight instead of the Engine 2 shadow.")
    modes.add_argument("--compare-t144", action="store_true", help="Replay the registered T144 shadow arms.")
    parser.add_argument("--bank-revision", help="Expected loaded question bank revision for T144 (e.g. v37).")
    parser.add_argument("--comparison-out", type=Path, help="Write the T144 comparison JSON instead of replay JSONL.")
    parser.add_argument("--trace-dir", type=Path, help="Write one compressed evidence sidecar per T144 replay.")
    args = parser.parse_args(argv)
    if args.trace_dir is not None and (not args.compare_t144 or args.report):
        parser.error("--trace-dir requires a --compare-t144 replay.")
    if args.comparison_out and not (args.compare_t144 or args.report):
        parser.error("--comparison-out requires --compare-t144 or --report.")
    if args.report:
        rows = [json.loads(line) for path in args.report for line in path.read_text().splitlines()]
        return _write_report(summarize(rows), args.comparison_out)
    if args.compare_t144 and not (args.bank_revision or "").strip():
        parser.error("--compare-t144 requires --bank-revision for the seeded bank.")
    index, count = args.shard
    if args.weeks < 1 or not 0 <= index < count or len(args.seeds) != len(set(args.seeds)):
        parser.error("Use a positive week count, a valid zero-based shard and distinct seeds.")
    profiles = dict(discover_dev_students())
    requested = set(args.students or profiles)
    if args.students and len(args.students) == 1 and args.students[0].isascii() and args.students[0].isdecimal():
        limit = int(args.students[0])
        if not 1 <= limit <= len(profiles):
            parser.error("Student count must be within the development cohort.")
        requested = set(sorted(profiles)[:limit])
    if unknown := requested - profiles.keys():
        parser.error(f"Use development profile IDs. Unknown: {', '.join(sorted(unknown))}")
    selected = [(sid, profiles[sid]) for sid in sorted(requested)[index::count]]

    from psycopg.conninfo import conninfo_to_dict

    url = os.environ.get("DATABASE_URL", "")
    database = conninfo_to_dict(url).get("dbname", "")
    if not re.fullmatch(r"funda_test_[a-z0-9_]+", database):
        parser.error("Set DATABASE_URL to a dedicated PostgreSQL database named funda_test_<suffix>.")
    os.environ.update(
        P1_PRESET="d019", P1_KG_FROM_PG="1", P1_STUDENTS="S026", ENGINE2_SHADOW="0",
        FUNDA_TRACING="off", LLM_FAKE="1", LLM_MODEL="", LLM_API_KEY="", EMBEDDING_MODEL="",
        LITELLM_LOCAL_MODEL_COST_MAP="True", HARNESS_PATH=str(ROOT),
    )
    if args.compare_t144:
        os.environ["GENERATE_QUESTION"] = "off"
        fixture_hashes, roster_sha = t144.visible_fixtures(profiles)
        runtime = t144.runtime_provenance()
    os.environ.pop("T020_GUESS", None)
    with tempfile.TemporaryDirectory(prefix="funda-proof-eval-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        w = build_world()
        if args.compare_t144:
            registration = {
                "protocol": "T144",
                **t144.loaded_bank(args.bank_revision.strip()),
                **runtime,
                "visible_roster_sha256": roster_sha,
            }
            rows = dev_rows(w, None, selected, args.seeds, args.weeks, registration=registration,
                            fixture_hashes=fixture_hashes, trace_dir=args.trace_dir)
            if args.comparison_out:
                return _write_report(t144.comparison_bundle(list(rows), profiles), args.comparison_out)
            else:
                for row in rows:
                    print(json.dumps(row, sort_keys=True), flush=True)
            return
        if args.compare_repeat_weight:
            for row in dev_rows(w, None, selected, args.seeds, args.weeks, compare_repeat_weight=True):
                print(json.dumps(row, sort_keys=True), flush=True)
            return
        from prototype.api.engine2 import shadow

        with shadow.connect() as conn:
            engine2 = shadow.open_engine(conn, read_only=True)
            for row in dev_rows(w, engine2, selected, args.seeds, args.weeks):
                print(json.dumps(row, sort_keys=True), flush=True)


def _write_report(report, path):
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if path is None:
        print(payload, end="")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload, encoding="utf-8")
    return 2 if {"INCOMPLETE", t144.NOT_BUILT}.intersection(report.get("candidate_status", {}).values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
