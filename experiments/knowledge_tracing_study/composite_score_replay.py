"""Held-out ASSISTments composite-score forecasting without post-outcome filtering.

The target is recorded score == 1; score < 1 includes partial credit, hints or
other scoring rules and is not a first-answer error or a mastery label. Source
data are streamed from the archive and only sampled learners enter memory.
"""

import argparse
import csv
import io
import json
import math
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .assistments_sample import sample_user
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import fit_bkt
from .real_data import sha256
from .replay import brier_log, paired_brier_intervals, split


def load_sample(path, modulus):
    if modulus < 1:
        raise ValueError("sampling modulus must be positive")
    events = defaultdict(list)
    stats = Counter()
    with zipfile.ZipFile(path) as archive:
        names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("expected one CSV")
        with archive.open(names[0]) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                stats["source_rows"] += 1
                learner = row.get("user_id", "")
                if not sample_user(learner, modulus):
                    continue
                stats["sampled_rows"] += 1
                # Filtering on content metadata and missingness only, never
                # final attempts, hints or an observed score category.
                item, skill, event_id = (row.get(k, "") for k in ("problem_id", "skill_id", "problem_log_id"))
                if not item or not skill or not event_id or row.get("original") != "1":
                    stats["excluded_missing_or_nonmain"] += 1
                    continue
                if row.get("problem_type") == "open_response":
                    stats["excluded_open_response"] += 1
                    continue
                try:
                    score = Decimal(row.get("correct", ""))
                    time = datetime.fromisoformat(row.get("start_time", ""))
                    if not score.is_finite() or not 0 <= score <= 1:
                        raise ValueError("invalid score")
                except (InvalidOperation, ValueError):
                    stats["excluded_invalid_score_or_time"] += 1
                    continue
                events[learner].append((time, event_id, item, skill, int(score == 1)))
    histories = {}
    for learner, rows in events.items():
        ids, times = Counter(r[1] for r in rows), Counter(r[0] for r in rows)
        if any(t.tzinfo is not None for t, *_ in rows):
            stats["excluded_mixed_or_zoned_learner"] += len(rows)
            continue
        for time, event_id, item, skill, y in sorted(rows):
            if ids[event_id] != 1 or times[time] != 1:
                stats["excluded_duplicate_or_tied"] += 1
                continue
            histories.setdefault((learner, skill), []).append((item, y))
    return histories, dict(stats)


def evaluate(histories):
    calibration = defaultdict(lambda: [0, 0])
    for (learner, _), seq in histories.items():
        if split(learner) == "train":
            for item, y in seq:
                calibration[item][0] += y
                calibration[item][1] += 1

    def difficulty(item):
        success, n = calibration[item]
        p = (success + 10) / (n + 20)
        return -math.log(p / (1 - p))

    dev = [
        [(difficulty(item), 0.0, y) for item, y in seq]
        for (learner, _), seq in histories.items()
        if split(learner) == "development"
    ]
    if not dev:
        raise ValueError("no development histories")
    pfa, lkt, bkt = fit_counts(dev), fit_counts(dev, recent=True), fit_bkt(dev)
    results = defaultdict(list)
    clusters = defaultdict(lambda: defaultdict(list))
    for (learner, _), seq in histories.items():
        if split(learner) != "test":
            continue
        models = {
            "pfa": Counts(pfa),
            "lkt": Counts(lkt, True),
            "grid_irt": GridIRT(),
            "laplace": LaplaceIRT(),
            "elo": Elo(),
            "bkt_fitted": BKT(*bkt),
        }
        for item, outcome in seq:
            d = difficulty(item)
            for name, model in models.items():
                prediction = model.predict(d, 0.0)
                results[name].append((prediction, outcome))
                clusters[learner][name].append((prediction - outcome) ** 2)
                if isinstance(model, Counts):
                    model.observe(outcome)
                else:
                    model.observe(outcome, d, 0.0)
    if not clusters:
        raise ValueError("no test histories")
    return {
        "test_learners": len(clusters),
        "metrics": {k: brier_log(v) for k, v in results.items()},
        "paired_brier_intervals_vs_grid": paired_brier_intervals(clusters),
        "model_parameters_development": {"pfa": pfa, "lkt": lkt, "bkt": bkt},
        "calibration_train_items": len(calibration),
    }


def run(path, modulus=200):
    histories, counts = load_sample(path, modulus)
    return {
        "dataset_sha256": sha256(path),
        "sample_rate_nominal": 1 / modulus,
        "source_counts": counts,
        "evaluation": evaluate(histories),
        "limitations": [
            "Target score==1 mixes correctness, hints and source scoring policy; not independent mastery.",
            "Learner-hash sample is not necessarily population representative.",
            "Missing skills, tied timestamps and repeated IDs are excluded; format guessing floor is unknown.",
            "Observational scores support forecast comparisons, not counterfactual question routing.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--modulus", type=int, default=200)
    args = parser.parse_args()
    result = run(args.archive, args.modulus)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
