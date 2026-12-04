"""Compare frozen difficulty initializations on disjoint real learners."""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from .forget_se import load
from .item_calibration import fit
from .predictors import GridIRT
from .replay import brier_log, sequences, split


def run(path):
    data, exclusions = sequences(load(path))
    train = [(u, e.item, e.binary_outcome) for (u, _), events in data.items() if split(u) == "train" for e in events]
    fitted = fit(train, version="forget-se-train-1pl")
    aggregate = defaultdict(lambda: [0, 0])
    for _, item, answer in train:
        aggregate[item][0] += answer
        aggregate[item][1] += 1

    def raw(item):
        s, n = aggregate[item]
        p = (s + 10) / (n + 20)
        return -math.log(p / (1 - p))

    methods = {
        "neutral": lambda item: 0.0,
        "shrunk_raw": raw,
        "joint_map_1pl": lambda item: fitted.difficulty.get(item, 0.0),
    }
    scores, by_learner = defaultdict(list), defaultdict(lambda: defaultdict(list))
    cold_items = total = 0
    for (learner, _), events in data.items():
        if split(learner) != "test":
            continue
        models = {method: GridIRT() for method in methods}
        for event in events:
            y = event.binary_outcome
            total += 1
            cold_items += event.item not in fitted.difficulty
            for name, difficulty in methods.items():
                d = difficulty(event.item)
                model = models[name]
                p = model.predict(d)
                scores[name].append((p, y))
                by_learner[learner][name].append((p - y) ** 2)
                model.observe(y, d)
    # Learner-cluster paired intervals, identical resamples across arms.
    from random import Random

    rng = Random(918)
    learners = sorted(by_learner)
    diffs = defaultdict(list)
    if learners:
        for _ in range(1000):
            sampled = [rng.choice(learners) for _ in learners]
            for name in ("shrunk_raw", "joint_map_1pl"):
                pairs = [
                    a - b for u in sampled for a, b in zip(by_learner[u][name], by_learner[u]["neutral"], strict=True)
                ]
                diffs[name].append(sum(pairs) / len(pairs))
    intervals = {name: [sorted(values)[25], sorted(values)[975]] for name, values in diffs.items()}
    return {
        "dataset_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "split": "learner hash: 60% calibration, 20% development, 20% test",
        "calibration_version": fitted.version,
        "converged": fitted.converged,
        "calibration_observations": len(train),
        "calibrated_items": len(fitted.difficulty),
        "test_learners": len(learners),
        "test_observations": total,
        "test_observations_new_item": cold_items,
        "excluded": exclusions,
        "metrics": {name: brier_log(records) for name, records in scores.items()},
        "paired_brier_difference_vs_neutral_95ci": intervals,
        "limitations": [
            "exploratory numeric ordering; first response and help not verified",
            "all model parameters and prior strength are illustrative",
            "1PL assumes static ability and no guessing",
            "observational prediction, not true difficulty recovery or learning effects",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = run(args.forget_se)
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
