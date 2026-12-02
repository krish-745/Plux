"""Measure first-proof accuracy on the prototype planner with development profiles."""
from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from collections import Counter, defaultdict, deque
from contextlib import nullcontext
from math import sqrt
from pathlib import Path
from unittest.mock import patch

import yaml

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
from experiments.prototype_1_3.settings import PRESETS

ROOT = Path(__file__).resolve().parents[1]
SIMULATORS = ("sim1", "sim1b")
TRUE_MASTERY_BAR = 0.80
FALSE_PROVEN_LIMIT = 0.05
DEVELOPMENT_SIZE = 132
SEEDS = (0, 1, 2)
WEEKS = 8
HALF_REPEAT_ARM = "half_repeat_weight"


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

    def __init__(self, store, compare_repeat_weight=False):
        self.append = store.append_event
        self.answers = deque()
        self.checks = Counter()
        self.first = {}
        self.events = 0
        self.eligible = 0
        self.persisted = []
        self.candidate = HalfRepeatProofs(store) if compare_repeat_weight else None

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
        if not previous.proficiency_demonstrated and current.proficiency_demonstrated:
            self.first.setdefault(recorded.node_id, (truth_at_transition, self.checks[recorded.node_id]))
        if self.candidate is not None:
            self.candidate.record(recorded, previous, truth_at_transition, self.checks[recorded.node_id])
        return recorded, previous, current

    def result(self):
        return {
            "events": self.events,
            "eligible_evidence": self.eligible,
            **proof_counts(self.first),
        }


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


def replay(w, engine2, sid, truth, seed, simulator, weeks, *, compare_repeat_weight=False):
    from experiments.prototype_1_3 import verify

    learner = _clone_student(w, sid, "proofeval")
    try:
        student = make_student(w, truth, seed, simulator)
        observer = FirstProofs(w.store, compare_repeat_weight)
        shadow = None if compare_repeat_weight else ShadowProofs(engine2, student)
        invalid = 0
        # The cloned plan was issued at the source learner's clock.
        issued_states = w.states(learner)
        with patch.object(w.store, "append_event", observer.record):
            for _ in range(weeks):
                # As in e12, the answers for each week come from the plan issued at its start.
                _, plan = w.latest(learner)
                for block in plan["week"]["blocks"]:
                    graded, truth_after = graded_block(w, learner, block, student, observer)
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
        _, plan = w.latest(learner)
        violations = verify.verify_plan(plan, w.profile(learner), w.kg, issued_states, w.buddy.rules)
        current = observer.result()
        other = {"d": shadow.result()} if shadow is not None else {
            HALF_REPEAT_ARM: {
                "events": current["events"], "eligible_evidence": current["eligible_evidence"],
                **observer.candidate.result(),
            },
        }
        return {
            "arms": {"c": current, **other},
            "invalid_plans": invalid, "final_verifier_violations": violations,
        }
    finally:
        _drop_student(w, learner)


def dev_rows(w, engine2, profiles, seeds, weeks, *, preset, compare_repeat_weight=False):
    from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
    from experiments.prototype_1_3.orchestrator import PlanInvalid

    for sid, path in profiles:
        visible = yaml.safe_load(path.read_text(encoding="utf-8"))
        hidden_path = path.parent.parent / "hidden" / f"{sid}.yaml"
        truth = yaml.safe_load(hidden_path.read_text(encoding="utf-8"))
        try:
            _ensure_student_loaded(w, sid, visible)
            reason = None
        except (PlanInvalid, PlanningTimeout, RulesInfeasible) as error:
            reason = str(error)
        for seed in seeds:
            for simulator in SIMULATORS:
                row = {"student": sid, "seed": seed, "simulator": simulator, "weeks": weeks, "preset": preset}
                if compare_repeat_weight:
                    row["compare_repeat_weight"] = True
                if reason is not None:
                    yield {**row, "blocked": reason}
                else:
                    yield {**row, **replay(w, engine2, sid, truth, seed, simulator, weeks,
                                           compare_repeat_weight=compare_repeat_weight)}


def _wilson95(successes, total):
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    scale = 1 + z**2 / total
    center = (p + z**2 / (2 * total)) / scale
    margin = z * sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / scale
    return [max(0.0, center - margin), min(1.0, center + margin)]


def _group_metrics(group, arm, *, paired):
    counts = Counter(dict.fromkeys(
        ("events", "eligible_evidence", "proofs", "false_proofs", "checks_on_proven_topics", "unscored_proofs"),
        0,
    ))
    scored = [row for row in group if "blocked" not in row]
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
        "false_proven_wilson95": _wilson95(counts["false_proofs"], proofs),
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
    groups = defaultdict(list)
    seen = set()
    weeks = {row["weeks"] for row in rows}
    if len(weeks) != 1:
        raise ValueError("Reports must come from a single replay horizon and contain at least one row.")
    presets = {row.get("preset", "d019") for row in rows}
    if len(presets) != 1:
        raise ValueError("Use outputs from one proof preset per report.")
    preset = presets.pop()
    proof_rule = PRESETS[preset]["proof_rule"]
    modes = {row.get("compare_repeat_weight", False) for row in rows}
    if len(modes) != 1:
        raise ValueError("Use outputs from one replay mode per report.")
    paired = modes.pop()
    arms = ("c", HALF_REPEAT_ARM) if paired else ("c", "d")
    for row in rows:
        identity = row["simulator"], row["seed"], row["student"]
        if identity in seen:
            raise ValueError(f"Duplicate replay: {identity}")
        if "blocked" not in row:
            scores = row.get("arms")
            missing = [
                arm for arm in arms
                if not isinstance(scores, dict) or not isinstance(scores.get(arm), dict)
            ]
            if missing:
                mode = "Paired replay" if paired else "Replay"
                raise ValueError(f"{mode} {identity} is missing arm scores: {', '.join(missing)}")
            for arm in arms:
                total = scores[arm].get("proofs")
                false = scores[arm].get("false_proofs")
                if type(total) is not int or type(false) is not int or not 0 <= false <= total:
                    raise ValueError(f"Replay {identity}, arm {arm}, has invalid proof counts.")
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
            "preset": preset,
            "plans_issued_by": preset,
            "proof_rules": {"c": proof_rule, HALF_REPEAT_ARM: f"{proof_rule} with half Elo step for eligible repeats"},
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
        "preset": preset,
        "proof_rules": {"c": proof_rule, "d": "engine2 unit shadow"},
        "shadow_truth": "mean simulated mastery over all mapped unit members, at first proof",
        "true_mastery_bar": TRUE_MASTERY_BAR,
        "false_proven_limit": FALSE_PROVEN_LIMIT,
        "groups": results,
        "pooled_by_simulator": pooled,
    }


def main(argv=None):
    from prototype.api.config import get_p1_settings

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=sorted(PRESETS), default=get_p1_settings().preset)
    parser.add_argument("--students", nargs="+", help="Limit the replay to these development profile IDs.")
    parser.add_argument("--seeds", nargs="+", default=SEEDS, type=int)
    parser.add_argument("--weeks", default=WEEKS, type=int)
    parser.add_argument("--shard", nargs=2, default=(0, 1), type=int, metavar=("INDEX", "COUNT"))
    parser.add_argument("--report", type=Path, nargs="+", help="Summarize replay JSONL from one or more shards.")
    parser.add_argument("--compare-repeat-weight", action="store_true",
                        help="Score persisted answers with half repeat Elo weight instead of the Engine 2 shadow.")
    args = parser.parse_args(argv)
    if args.report:
        rows = [json.loads(line) for path in args.report for line in path.read_text().splitlines()]
        print(json.dumps(summarize(rows), indent=2))
        return
    index, count = args.shard
    if args.weeks < 1 or not 0 <= index < count or len(args.seeds) != len(set(args.seeds)):
        parser.error("Use a positive week count, a valid zero-based shard and distinct seeds.")
    profiles = dict(discover_dev_students())
    requested = set(args.students or profiles)
    if unknown := requested - profiles.keys():
        parser.error(f"Use development profile IDs. Unknown: {', '.join(sorted(unknown))}")
    selected = [(sid, profiles[sid]) for sid in sorted(requested)[index::count]]

    from psycopg.conninfo import conninfo_to_dict

    url = os.environ.get("DATABASE_URL", "")
    database = conninfo_to_dict(url).get("dbname", "")
    if not re.fullmatch(r"funda_test_[a-z0-9_]+", database):
        parser.error("Set DATABASE_URL to a dedicated PostgreSQL database named funda_test_<suffix>.")
    os.environ.update(
        P1_PRESET=args.preset, P1_KG_FROM_PG="1", P1_STUDENTS="S026", ENGINE2_SHADOW="0",
        FUNDA_TRACING="off", LLM_FAKE="1", LLM_MODEL="", LLM_API_KEY="", EMBEDDING_MODEL="",
        LITELLM_LOCAL_MODEL_COST_MAP="True", HARNESS_PATH=str(ROOT),
    )
    os.environ.pop("T020_GUESS", None)
    with tempfile.TemporaryDirectory(prefix="funda-proof-eval-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        w = build_world()
        if args.compare_repeat_weight:
            for row in dev_rows(w, None, selected, args.seeds, args.weeks,
                                preset=args.preset, compare_repeat_weight=True):
                print(json.dumps(row, sort_keys=True), flush=True)
            return
        from prototype.api.engine2 import shadow

        with shadow.connect() as conn:
            engine2 = shadow.open_engine(conn, read_only=True)
            for row in dev_rows(w, engine2, selected, args.seeds, args.weeks, preset=args.preset):
                print(json.dumps(row, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
