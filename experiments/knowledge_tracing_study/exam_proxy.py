"""Descriptive, provisional FORGET-SE quiz/exam cross-check.

Run: python -m experiments.knowledge_tracing_study.exam_proxy --forget-se PATH --exam PATH

The dataset README (https://github.com/alyssa-sha/FORGET-SE/blob/main/README.md)
describes sequence_id as a KC identifier, KC1..KC10 as binary exam performance,
and log_id as a de-identified timestamp. Matching numeric IDs and assuming quiz
interactions precede the final exam are provisional: neither mapping nor event
ordering relative to the exam is independently verified. No elapsed times are
inferred. This observational cross-check is neither causal nor independent
verification of mastery. Exam and quiz content, assistance, first attempts, and
score semantics are unknown; the sample is selected and small. Brier scores are
pooled learner-KC pairs, not independent observations or population estimates.
Never output individual rows, identifiers, predictions, outcomes or grades.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict

from . import forget_se, replay

KCS = tuple(str(i) for i in range(1, 11))


def run(quiz_path, exam_path):
    try:
        events = forget_se.load(quiz_path)
    except ValueError:
        raise ValueError("invalid FORGET-SE quiz data") from None
    with open(exam_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"user_id", *(f"KC{k}" for k in KCS)}
        if (
            not reader.fieldnames
            or not required.issubset(reader.fieldnames)
            or len(reader.fieldnames) != len(set(reader.fieldnames))
        ):
            raise ValueError("invalid exam CSV schema")
        rows = list(reader)
    # Count before validation or joining: all instances of a duplicate ID are excluded.
    counts = Counter(row.get("user_id", "") for row in rows)
    unique = {}
    for row in rows:
        learner = row.get("user_id", "")
        if not learner or counts[learner] != 1:
            continue
        if any(row.get(f"KC{k}") not in ("0", "1") for k in KCS):
            continue
        unique[learner] = row

    sequences, exclusions = replay.sequences(events)
    train_counts = defaultdict(lambda: [0, 0])
    for learner, row in unique.items():
        if replay.split(learner) == "train":
            for kc in KCS:
                train_counts[kc][0] += int(row[f"KC{kc}"])
                train_counts[kc][1] += 1

    scored = []
    learners = set()
    for (learner, kc), seq in sequences.items():
        if learner not in unique or replay.split(learner) != "test" or kc not in KCS:
            continue
        # Fixed Laplace-smoothed quiz rate. Only distinct, untied binary quiz
        # events selected by replay.sequences contribute; no test exam fitting.
        quiz_p = (1 + sum(e.binary_outcome for e in seq)) / (2 + len(seq))
        successes, total = train_counts[kc]
        baseline = (1 + successes) / (2 + total)
        outcome = int(unique[learner][f"KC{kc}"])
        scored.append((quiz_p, baseline, outcome))
        learners.add(learner)
    n = len(scored)
    return {
        "status": "exploratory descriptive cross-check",
        "split": "replay SHA-256 learner split: train 60%, development 20%, test 20%; test learners held out",
        "mapping": "provisional exact sequence_id 1..10 to KC1..KC10; other IDs excluded",
        "denominators": {
            "quiz_rows": len(events),
            "quiz_learners": len({e.learner for e in events}),
            "exam_rows": len(rows),
            "exam_nonempty_distinct_ids": len(counts) - ("" in counts),
            "duplicate_exam_ids": sum(1 for k, v in counts.items() if k and v > 1),
            "duplicate_exam_rows_excluded": sum(v for k, v in counts.items() if k and v > 1),
            "empty_exam_id_rows_excluded": counts[""],
            "unique_valid_exam_learners": len(unique),
            "unique_invalid_exam_rows_excluded": sum(
                1
                for row in rows
                if row.get("user_id", "") and counts[row["user_id"]] == 1 and row["user_id"] not in unique
            ),
            "training_exam_learners": sum(replay.split(k) == "train" for k in unique),
            "test_exam_learners": sum(replay.split(k) == "test" for k in unique),
            "test_matched_learners": len(learners),
            "test_matched_learner_kc_pairs": n,
            "unmapped_quiz_rows": sum(e.skill not in KCS for e in events),
            "quiz_rows_excluded_by_replay": exclusions,
        },
        "metrics": {
            "quiz_rate_brier": sum((p - y) ** 2 for p, _, y in scored) / n if n else None,
            "training_kc_rate_brier": sum((p - y) ** 2 for _, p, y in scored) / n if n else None,
        },
        "methods": (
            "Quiz prediction: (1 + eligible binary successes)/(2 + e"
            "ligible attempts); frozen baseline: (1 + training exam "
            "KC successes)/(2 + training exam learners). Brier is av"
            "eraged over the same matched test learner-KC pairs."
        ),
        "limitations": [
            "Numeric KC correspondence is assumed from documented identifiers and is not independently validated.",
            (
                "Quiz log_id order and whether all quiz events precede t"
                "he exam are unverified; no exam timestamp is available."
            ),
            (
                "Partial quiz scores, repeated items and tied order toke"
                "ns are excluded by the existing replay filter; item and"
                " assistance semantics are unknown."
            ),
            (
                "All duplicate exam IDs are excluded, including identica"
                "l rows; excluded or unmatched learners can bias the sel"
                "ected sample."
            ),
            (
                "Exam KC outcomes and quiz scores are imperfect observat"
                "ional measures; exam content and independence are unver"
                "ified."
            ),
            (
                "Descriptive associations and prediction errors do not e"
                "stablish causality, learning gains, retention, or verif"
                "ied independent mastery."
            ),
            "Learner-KC pairs are clustered within learners; no uncertainty interval or generalization claim is made.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--exam", required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.forget_se, args.exam), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
