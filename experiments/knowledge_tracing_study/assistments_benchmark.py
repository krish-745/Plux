"""Bounded-prefix ASSISTments replay; exploratory, not population-representative."""

import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from itertools import islice
from pathlib import Path

from .predictors import BKT, Counts, Elo, GridIRT, fit_counts
from .real_data import iter_assistments
from .replay import brier_log, split


def run(path, limit=100000):
    if limit < 1:
        raise ValueError("limit must be positive")
    rows = list(islice(iter_assistments(path), limit))
    # Group all appearances of each log before choosing evidence. Multi-skill
    # logs are excluded entirely instead of silently dropping additional tags.
    by_id = defaultdict(list)
    for row in rows:
        if row.event_id:
            by_id[row.event_id].append(row)
    retained, reasons = [], Counter()
    for group in by_id.values():
        if len(group) != 1:
            reasons["multirow_event"] += 1
            continue
        row = group[0]
        if not row.eligible_practice or row.item_type == "open_response" or not row.timestamp:
            reasons["ineligible_or_missing"] += 1
            continue
        try:
            time = datetime.fromisoformat(row.timestamp)
        except ValueError:
            reasons["invalid_time"] += 1
            continue
        retained.append((row, time))
    # Ties within a learner do not yield an arbitrary causally ordered response.
    collisions = Counter((r.learner, time) for r, time in retained)
    groups = defaultdict(list)
    for row, time in retained:
        if collisions[(row.learner, time)] > 1:
            reasons["tied_learner_timestamp"] += 1
            continue
        groups[(row.learner, row.skills[0])].append((time, row))
    for group in groups.values():
        group.sort(key=lambda pair: pair[0])
    counts = defaultdict(lambda: [0, 0])
    for (learner, _), group in groups.items():
        if split(learner) == "train":
            for _, row in group:
                counts[row.item][0] += row.outcome
                counts[row.item][1] += 1

    def difficulty(item):
        successes, n = counts[item]
        p = (successes + 10) / (n + 20)
        return -math.log(p / (1 - p))

    dev = [
        [(difficulty(row.item), 0.0, row.outcome) for _, row in group]
        for (learner, _), group in groups.items()
        if split(learner) == "development"
    ]
    if not dev:
        raise ValueError("no eligible development events in selected prefix")
    pfa, lkt = fit_counts(dev), fit_counts(dev, recent=True)
    scores, learners = defaultdict(list), set()
    for (learner, _), group in groups.items():
        if split(learner) != "test":
            continue
        learners.add(learner)
        models = {
            "pfa": Counts(pfa),
            "lkt_recency": Counts(lkt, True),
            "grid_irt": GridIRT(),
            "fast_elo": Elo(),
            "bkt": BKT(),
        }
        for _, row in group:
            d, y = difficulty(row.item), row.outcome
            for name, model in models.items():
                scores[name].append((model.predict(d, 0), y))
                if isinstance(model, Counts):
                    model.observe(y)
                else:
                    model.observe(y, d, 0)
    return {
        "source": "ASSISTments 2012-13 archive",
        "source_rows_read": len(rows),
        "row_limit": limit,
        "test_learners": len(learners),
        "excluded_event_counts": dict(reasons),
        "metrics": {name: brier_log(events) for name, events in scores.items()},
        "limitations": [
            "bounded file prefix, not a representative sample",
            (
                "filtering on final attempt and hint counts conditions o"
                "n post-answer behavior and biases this sample; results "
                "are diagnostic only"
            ),
            "event eligibility is conservative but first-action and help semantics require audit",
            "duplicate event rows outside the prefix cannot be detected",
            "no format-aware guessing; untuned BKT and Elo",
            "source timestamps have no verified timezone; ordering is within learner only",
            "observational next-answer accuracy, not a routing or mastery comparison",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--limit", type=int, default=100000)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.archive, args.limit)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
