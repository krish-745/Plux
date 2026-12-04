"""FSRS versus fixed ladder on observed ASSISTments repeated-item scores.

The two rules are replayed on exactly the same recorded responses. A simple
logistic calibration maps each rule's pre-answer state to composite-score
probability, fitted on development learners and scored on held-out learners.
This is an observational prediction and schedule-disagreement study, not a
counterfactual evaluation of the schedules' effects on learning.
"""

import argparse
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from datetime import UTC
from pathlib import Path

import numpy as np

from experiments.prototype_2.memory import AGAIN, GOOD, Fsrs

from ..replay import split
from ..review import Ladder
from ..review_benchmark import DEFAULT_WEIGHTS
from ..temporal_real_followup import load_sample


def replay(records):
    """Score prior-card states before the answer; first event initializes each card.

    Ignore overlapping events and later same-day answers for each item. Times
    are interpreted in an arbitrary fixed-offset clock, not established UTC.
    """
    rows = []
    excluded = Counter()
    fsrs = Fsrs(DEFAULT_WEIGHTS)
    for learner, events in sorted(records.items()):
        states = {}
        previous_end = None
        for start, end, _, item, _skill, outcome in sorted(events):
            if previous_end is not None and start <= previous_end:
                excluded["overlapping_events"] += 1
                previous_end = max(previous_end, end)
                continue
            previous_end = end
            at = start.replace(tzinfo=UTC)
            state = states.get(item)
            if state is not None and at.date() == state["last"].date():
                excluded["same_day_item_events"] += 1
                continue
            grade = GOOD if outcome else AGAIN
            if state is None:
                ladder = Ladder()
                next_due = ladder.observe(bool(outcome), at.timestamp() / 86400)
                states[item] = {"fsrs": fsrs.start(grade, at), "ladder": ladder, "last": at, "ladder_due": next_due}
                excluded["card_initializations"] += 1
                continue
            gap = (at - state["last"]).total_seconds() / 86400
            fsrs_due = fsrs.due_at(state["fsrs"], 0.9)
            ladder_interval = state["ladder_due"] - state["last"].timestamp() / 86400
            recall = max(1e-8, min(1 - 1e-8, fsrs.recall_at(state["fsrs"], at)))
            rows.append(
                {
                    "learner": learner,
                    "outcome": outcome,
                    "gap_days": gap,
                    "fsrs_feature": math.log(recall / (1 - recall)),
                    "ladder_feature": math.log1p(gap / ladder_interval),
                    "fsrs_due": at >= fsrs_due,
                    "ladder_due": at.timestamp() / 86400 >= state["ladder_due"],
                    "fsrs_scheduled_days": (fsrs_due - state["last"]).total_seconds() / 86400,
                    "ladder_scheduled_days": ladder_interval,
                }
            )
            state["fsrs"] = fsrs.review(state["fsrs"], grade, at)
            state["ladder_due"] = state["ladder"].observe(bool(outcome), at.timestamp() / 86400)
            state["last"] = at
    return rows, dict(excluded)


def design(rows, method):
    feature = method + "_feature"
    return np.array([[1.0, row[feature]] for row in rows]), np.array([row["outcome"] for row in rows], dtype=float)


def predict(x, beta):
    z = np.clip(x @ beta, -30, 30)
    return 1 / (1 + np.exp(-z))


def fit(rows, method, penalty=0.01):
    if len(rows) < 2:
        raise ValueError("at least two development rows required")
    x, y = design(rows, method)
    beta = np.zeros(2)
    regularizer = np.array([0.001, penalty])

    def objective(b):
        p = np.clip(predict(x, b), 1e-12, 1 - 1e-12)
        return float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p)) + 0.5 * np.sum(regularizer * b * b))

    for _ in range(100):
        p = predict(x, beta)
        gradient = x.T @ (p - y) / len(y) + regularizer * beta
        hessian = (x.T * (p * (1 - p))) @ x / len(y) + np.diag(regularizer)
        step = np.linalg.solve(hessian, gradient)
        scale = 1.0
        old = objective(beta)
        for _ in range(30):
            candidate = beta - scale * step
            if objective(candidate) <= old:
                break
            scale *= 0.5
        beta = candidate
        if np.linalg.norm(scale * step) < 1e-8:
            return beta
    raise RuntimeError(f"{method} calibration failed to converge")


def loss(p, y):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return {"brier": float(np.mean((p - y) ** 2)), "log_loss": float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p)))}


def evaluate(rows, draws=2000):
    development = [r for r in rows if split(r["learner"]) == "development"]
    test = [r for r in rows if split(r["learner"]) == "test"]
    if not development or not test or draws < 2:
        raise ValueError("nonempty development and test data and at least two bootstrap draws required")
    forecasts, out = {}, {}
    for method in ("fsrs", "ladder"):
        beta = fit(development, method)
        x, y = design(test, method)
        p = predict(x, beta)
        forecasts[method] = p
        due = [r for r in test if r[method + "_due"]]
        not_due = [r for r in test if not r[method + "_due"]]
        out[method] = {
            "test": loss(p, y),
            "calibration_coefficients_development": beta.tolist(),
            "due_count": len(due),
            "due_fraction": len(due) / len(test),
            "due_score_one_rate": sum(r["outcome"] for r in due) / len(due) if due else None,
            "not_due_count": len(not_due),
            "not_due_score_one_rate": sum(r["outcome"] for r in not_due) / len(not_due) if not_due else None,
            "mean_scheduled_days": sum(r[method + "_scheduled_days"] for r in test) / len(test),
        }
    by_learner = defaultdict(list)
    difference = (forecasts["fsrs"] - y) ** 2 - (forecasts["ladder"] - y) ** 2
    for row, d in zip(test, difference, strict=True):
        by_learner[row["learner"]].append(float(d))
    names = sorted(by_learner)
    rng = random.Random(2604)
    intervals = []
    for _ in range(draws):
        picked = rng.choices(names, k=len(names))
        differences = [d for learner in picked for d in by_learner[learner]]
        intervals.append(sum(differences) / len(differences))
    intervals.sort()
    return {
        "development_events": len(development),
        "development_learners": len({r["learner"] for r in development}),
        "test_events": len(test),
        "test_learners": len(names),
        "score_one_rate": float(np.mean(y)),
        "methods": out,
        "fsrs_minus_ladder_brier": float(np.mean(difference)),
        "paired_learner_bootstrap_95": [intervals[int(0.025 * (draws - 1))], intervals[int(0.975 * (draws - 1))]],
        "due_disagreement_fraction": sum(r["fsrs_due"] != r["ladder_due"] for r in test) / len(test),
    }


def run(path, modulus=20):
    records, counts = load_sample(path, modulus)
    rows, exclusions = replay(records)
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return {
        "source_sha256": digest.hexdigest(),
        "modulus": modulus,
        "source_counts": counts,
        "replay_exclusions": exclusions,
        "evaluation": evaluate(rows),
        "protocol": {
            "target": "recorded score equals 1; otherwise 0",
            "unit": "same learner and same problem, first eligible event on a later day",
            "fsrs": "Prototype 2 FSRS-6 default weights; 0.9 retention; binary AGAIN/GOOD",
            "ladder": "illustrative 1,3,7,14,30 day intervals; advance on success, down one on failure",
            "comparison": (
                "each state feature mapped to score probability via two-coefficient "
                "logistic fit on development learners"
            ),
            "test": "learner-disjoint holdout, paired learner bootstrap on same events",
        },
        "limitations": [
            "Logged return times were not randomized by FSRS or this ladder; "
            "neither counterfactual outcome is observed.",
            "Recorded score is composite and not a verified unaided first-answer recall outcome.",
            "Item repetition is a proxy for review, not independently verified Funda skill review.",
            "Timestamps are naive with unverified timezone/daylight-saving and may distort intervals.",
            "Ladder rung schedule is illustrative; exact historical D017 is not verified.",
            "FSRS parameters are stock, not fitted on target-domain recall data; binary grade mapping is assumed.",
            "Logistic calibration is observational, and a better forecast does not establish a better schedule.",
            "Learner sample and repeat selection may be unrepresentative; bootstrap excludes training uncertainty.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--modulus", type=int, default=20)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(run(args.archive, args.modulus), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
