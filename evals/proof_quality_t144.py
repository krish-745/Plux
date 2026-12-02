"""Offline shadow gates and paired development reporting for the T144 protocol."""
from __future__ import annotations

import math
import random
import re
from collections import Counter, defaultdict
from typing import NamedTuple

SIMULATORS = ("sim1", "sim1b")
TRUE_MASTERY_BAR = 0.80
FALSE_PROVEN_LIMIT = 0.05
RETENTION_FLOOR = 0.90
DEVELOPMENT_SIZE = 132
SEEDS = (0, 1, 2)
WEEKS = 8
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 144

REFERENCE = "d019"
HALF_REPEAT_ARM = "half_repeat_weight"
THREE_DISTINCT = "three_distinct"
SPACED_DISTINCT = "spaced_distinct"
ARMS = (REFERENCE, HALF_REPEAT_ARM, THREE_DISTINCT, SPACED_DISTINCT)
ARM_MODES = {
    REFERENCE: "reference",
    HALF_REPEAT_ARM: "shadow",
    THREE_DISTINCT: "shadow",
    SPACED_DISTINCT: "shadow",
    "fresh_proof_pool": "needs own plan replay",
}


class FirstProof(NamedTuple):
    mastery: float | None
    checks: int


class ShadowGates:
    """Gate declarations on the persisted answer and current D019 state only."""

    def __init__(self):
        self.first = {arm: {} for arm in (THREE_DISTINCT, SPACED_DISTINCT)}
        self.passes = defaultdict(dict)

    def record(self, event, current, truth, checks):
        if not (event.proof and event.proof.eligible and event.attempts == 1 and event.raw_score == 100):
            return
        topic, question, day = event.node_id, event.proof.question_id, event.timestamp_days
        earliest = self.passes[topic]
        earliest.setdefault(question, day)
        if not current.proficiency_demonstrated:
            return
        if len(earliest) >= 3:
            self.first[THREE_DISTINCT].setdefault(topic, FirstProof(truth, checks))
        if any(other != question and day - first_day >= 2 for other, first_day in earliest.items()):
            self.first[SPACED_DISTINCT].setdefault(topic, FirstProof(truth, checks))


def _classification(mastery):
    if mastery is None or not math.isfinite(mastery) or not 0 <= mastery <= 1:
        return "unscored"
    return "genuine" if mastery >= TRUE_MASTERY_BAR else "false"


def score_first_proofs(attempted, eligible, first_by_arm):
    """Keep proof identity paired within each replay when computing retention."""
    genuine_by_arm = {}
    scored = {}
    for arm in ARMS:
        first = first_by_arm[arm]
        genuine, false, unscored, checks = set(), 0, 0, 0
        for topic, (mastery, submitted_checks) in first.items():
            classification = _classification(mastery)
            if classification == "unscored":
                unscored += 1
                continue
            checks += submitted_checks
            if classification == "genuine":
                genuine.add(topic)
            else:
                false += 1
        genuine_by_arm[arm] = genuine
        scored[arm] = {
            "attempted_topics": len(attempted),
            "eligible_topics": len(eligible),
            "abstentions": len(attempted - first.keys()),
            "proofs": len(genuine) + false,
            "false_proofs": false,
            "genuine_proofs": len(genuine),
            "unscored_proofs": unscored,
            "checks_on_proven_topics": checks,
        }
    for arm in ARMS:
        scored[arm]["retained_genuine_proofs"] = len(genuine_by_arm[REFERENCE] & genuine_by_arm[arm])
        scored[arm]["baseline_genuine_proofs"] = len(genuine_by_arm[REFERENCE])
    return scored


METRICS = {
    "false_proven_rate": ("false_proofs", "proofs"),
    "genuine_retention": ("retained_genuine_proofs", "baseline_genuine_proofs"),
    "abstention_rate": ("abstentions", "attempted_topics"),
    "eligible_topic_rate": ("eligible_topics", "attempted_topics"),
    "checks_per_proof": ("checks_on_proven_topics", "proofs"),
}
COUNT_FIELDS = {"genuine_proofs", "unscored_proofs"} | {key for pair in METRICS.values() for key in pair}
BOOTSTRAP_METRICS = ("false_proven_rate", "genuine_retention")


def _ratio(counts, metric):
    numerator, denominator = (counts[key] for key in METRICS[metric])
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": numerator / denominator if denominator else None,
    }


def _intervals(by_student):
    """Draw one shared student sample per iteration for every arm and metric."""
    students = sorted(by_student)
    series = {}
    for arm in ARMS:
        for metric in BOOTSTRAP_METRICS:
            num, den = METRICS[metric]
            series[arm, metric] = [(by_student[sid][arm][num], by_student[sid][arm][den]) for sid in students]
    estimates = {key: [] for key in series}
    rng = random.Random(BOOTSTRAP_SEED)
    indices = range(len(students))
    for _ in range(BOOTSTRAP_DRAWS):
        sampled = rng.choices(indices, k=len(students))
        for key, values in series.items():
            numerator = sum(values[i][0] for i in sampled)
            denominator = sum(values[i][1] for i in sampled)
            if denominator:
                estimates[key].append(numerator / denominator)
    intervals = {}
    for key, values in estimates.items():
        values.sort()
        intervals[key] = {
            "lower": values[math.floor(0.025 * (len(values) - 1))] if values else None,
            "upper": values[math.ceil(0.975 * (len(values) - 1))] if values else None,
            "estimable_draws": len(values),
        }
    return intervals


def _metrics(rows):
    by_student = defaultdict(lambda: {arm: Counter() for arm in ARMS})
    for row in rows:
        if "blocked" in row:
            continue
        for arm in ARMS:
            by_student[row["student"]][arm].update(row["arms"][arm])
    intervals = _intervals(by_student)
    arm_metrics = {}
    for arm in ARMS:
        counts = Counter(dict.fromkeys(COUNT_FIELDS, 0))
        for scores in by_student.values():
            counts.update(scores[arm])
        ratios = {name: _ratio(counts, name) for name in METRICS}
        for metric in BOOTSTRAP_METRICS:
            ratios[metric]["ci95"] = intervals[arm, metric]
        arm_metrics[arm] = {"counts": dict(counts), **ratios}
    return {
        "arms": arm_metrics,
        "replays": len(rows),
        "blocked": sum("blocked" in row for row in rows),
        "rejected_plans": sum(row.get("invalid_plans", 0) for row in rows),
        "final_plans_with_verifier_findings": sum(bool(row.get("final_verifier_violations")) for row in rows),
    }


def _candidate_status(arm, groups, complete):
    if not complete:
        return "INCOMPLETE"
    scores = [group["arms"][arm] for group in groups]
    if any(score["false_proven_rate"]["value"] is None or score["genuine_retention"]["value"] is None
           for score in scores):
        return "INCOMPLETE"
    if any(score["false_proven_rate"]["value"] > FALSE_PROVEN_LIMIT
           or score["genuine_retention"]["value"] < RETENTION_FLOOR for score in scores):
        return "FAIL"
    return "PASS"


def _valid_counts(counts, baseline):
    return (
        COUNT_FIELDS <= counts.keys()
        and all(type(counts[key]) is int and counts[key] >= 0 for key in COUNT_FIELDS)
        and counts["false_proofs"] + counts["genuine_proofs"] == counts["proofs"]
        and counts["proofs"] + counts["unscored_proofs"] + counts["abstentions"] == counts["attempted_topics"]
        and counts["eligible_topics"] <= counts["attempted_topics"]
        and counts["baseline_genuine_proofs"] == baseline
        and counts["retained_genuine_proofs"] <= min(baseline, counts["genuine_proofs"])
    )


def comparison_bundle(rows, profile_ids):
    """Validate shard inputs and compare a single fixed-trace development protocol."""
    if not rows or {row.get("protocol") for row in rows} != {"T144"}:
        raise ValueError("Expected nonempty T144 replay rows.")
    weeks = {row["weeks"] for row in rows}
    provenance = {(row["bank_revision"], row["runtime_revision"], row["python_version"]) for row in rows}
    if len(weeks) != 1 or len(provenance) != 1 or not all(next(iter(provenance))):
        raise ValueError("T144 needs one horizon, one bank revision and one runtime revision.")
    seen = set()
    groups = defaultdict(list)
    pool_hashes = []
    profile_ids = set(profile_ids)
    for row in sorted(rows, key=lambda r: (r["simulator"], r["seed"], r["student"])):
        simulator, seed, student = identity = row["simulator"], row["seed"], row["student"]
        if simulator not in SIMULATORS or student not in profile_ids or identity in seen:
            raise ValueError(f"Unexpected or duplicate T144 replay: {identity}")
        if "blocked" not in row:
            scores = row["arms"]
            if scores.keys() != set(ARMS) or not COUNT_FIELDS <= scores[REFERENCE].keys():
                raise ValueError(f"Incomplete T144 arm scores: {identity}")
            baseline = scores[REFERENCE]["genuine_proofs"]
            if not all(_valid_counts(scores[arm], baseline) for arm in ARMS):
                raise ValueError(f"Inconsistent T144 arm counts: {identity}")
            if type(row["invalid_plans"]) is not int or row["invalid_plans"] < 0:
                raise ValueError(f"Invalid T144 rejected-plan count: {identity}")
            if not isinstance(row["final_verifier_violations"], list):
                raise ValueError(f"Missing T144 plan verification: {identity}")
            if not re.fullmatch(r"[0-9a-f]{64}", row["trace_sha256"]):
                raise ValueError(f"Invalid T144 trace hash: {identity}")
            pool_hashes.append({"simulator": simulator, "seed": seed, "student": student,
                                "trace_sha256": row["trace_sha256"]})
        seen.add(identity)
        groups[simulator, seed].append(row)
    full_grid = (
        weeks == {WEEKS} and len(profile_ids) == DEVELOPMENT_SIZE
        and seen == {(sim, seed, sid) for sim in SIMULATORS for seed in SEEDS for sid in profile_ids}
    )
    overall = _metrics(rows)
    by_simulator = {sim: _metrics([row for row in rows if row["simulator"] == sim]) for sim in SIMULATORS}
    complete = full_grid and not (
        overall["blocked"] or overall["rejected_plans"] or overall["final_plans_with_verifier_findings"]
        or any(arm["counts"]["unscored_proofs"] for arm in overall["arms"].values())
    )
    decisions = {
        arm: _candidate_status(arm, [overall, *by_simulator.values()], complete) for arm in ARMS if arm != REFERENCE
    }
    rank = sorted(
        (arm for arm, status in decisions.items() if status == "PASS"),
        key=lambda arm: (
            overall["arms"][arm]["false_proven_rate"]["value"],
            -overall["arms"][arm]["genuine_retention"]["value"],
            overall["arms"][arm]["checks_per_proof"]["value"],
        ),
    )
    bank, runtime, python = provenance.pop()
    return {
        "protocol": "T144",
        "split": "development",
        "plans_issued_by": REFERENCE,
        "bank_revision": bank,
        "runtime_revision": runtime,
        "python_version": python,
        "weeks": weeks.pop(),
        "expected_replays": DEVELOPMENT_SIZE * len(SEEDS) * len(SIMULATORS),
        "full_development_grid": full_grid,
        "complete_development_protocol": complete,
        "candidate_status": decisions,
        "eligible_candidates_ranked": rank,
        "arm_modes": ARM_MODES,
        "thresholds": {"false_proven": FALSE_PROVEN_LIMIT, "genuine_retention": RETENTION_FLOOR,
                       "true_mastery": TRUE_MASTERY_BAR},
        "bootstrap": {"seed": BOOTSTRAP_SEED, "draws": BOOTSTRAP_DRAWS, "cluster": "student"},
        "pooled": overall,
        "pooled_by_simulator": by_simulator,
        "groups": [{"simulator": sim, "seed": seed, **_metrics(group)}
                   for (sim, seed), group in sorted(groups.items())],
        "trace_hashes": pool_hashes,
    }
