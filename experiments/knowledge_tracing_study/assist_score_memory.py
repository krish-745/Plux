"""Exploratory timed repeat prediction of the recorded ASSISTments score.

Outcome is the composite event ``recorded score == 1``. A zero means a score
below one, not a verified incorrect first answer or unaided forgetting. Source
naive timestamps are interpreted in one common fixed-offset clock solely for
elapsed-gap calculations; daylight-saving and source time zone are unknown.
"""

import argparse
import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import memory_models
from .assistments_sample import sample_user
from .real_data import sha256
from .replay import split


def run(path, modulus=200):
    if modulus < 1:
        raise ValueError("sampling modulus must be positive")
    events = defaultdict(list)
    counts = Counter()
    with zipfile.ZipFile(path) as archive:
        names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("expected exactly one CSV")
        with archive.open(names[0]) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                counts["source_rows"] += 1
                learner = row.get("user_id", "")
                if not sample_user(learner, modulus):
                    continue
                counts["sampled_rows"] += 1
                if row.get("original") != "1" or row.get("problem_type") == "open_response":
                    counts["excluded_nonmain_or_open"] += 1
                    continue
                item = row.get("problem_id", "")
                identifier = row.get("problem_log_id", "")
                if not item or not identifier:
                    counts["excluded_missing_ids"] += 1
                    continue
                try:
                    score = Decimal(row.get("correct", ""))
                    time = datetime.fromisoformat(row.get("start_time", ""))
                    if not score.is_finite() or not 0 <= score <= 1 or time.tzinfo is not None:
                        raise ValueError("unexpected score or timestamp")
                except (InvalidOperation, ValueError):
                    counts["excluded_invalid_score_or_time"] += 1
                    continue
                # A synthetic UTC offset preserves observed intervals only if the
                # source used a fixed local offset; that assumption is disclosed.
                events[learner].append((time.replace(tzinfo=UTC), identifier, item, int(score == 1)))
    train, test = [], []
    for learner, rows in events.items():
        time_count = Counter(row[0] for row in rows)
        id_count = Counter(row[1] for row in rows)
        history = [
            memory_models.Event(learner, item, time, outcome)
            for time, event_id, item, outcome in sorted(rows)
            if time_count[time] == 1 and id_count[event_id] == 1
        ]
        if len(history) < 2:
            continue
        if split(learner) == "train":
            train.append(history)
        elif split(learner) == "test":
            test.append(history)
    train_examples, test_examples = memory_models.examples(train), memory_models.examples(test)
    if not train_examples or not test_examples:
        raise ValueError("no repeated items in one or both learner partitions")
    models = {name: memory_models.fit(train, name) for name in ("hlr", "time_logistic")}
    return {
        "source_sha256": sha256(path),
        "sample_rate_nominal": 1 / modulus,
        "source_counts": dict(counts),
        "training_learners": len(train),
        "test_learners": len(test),
        "training_repeated_item_events": len(train_examples),
        "test_repeated_item_events": len(test_examples),
        "test_score_one_rate": sum(row[2] for row in test_examples) / len(test_examples),
        "metrics": memory_models.compare(models, test),
        "limitations": [
            "Target is score equals 1; lower scores combine multiple actions and are not independent recall failures.",
            "Unknown source timezone and daylight-saving transitions can distort elapsed gaps.",
            "Learner hash sample and repeat events may be unrepresentative or selection-biased.",
            "Observed repeat prediction is not a comparison of counterfactual scheduling or fresh transfer.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--modulus", type=int, default=200)
    args = parser.parse_args()
    report = run(args.archive, args.modulus)
    Path(args.output).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
