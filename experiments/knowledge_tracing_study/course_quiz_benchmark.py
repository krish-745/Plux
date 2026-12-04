"""Static held-out learner item baseline on transformed university quiz tables.

This cannot evaluate chronology, assisted-versus-independent responses, or
knowledge-tracing transitions. Learner identifiers are scoped to each member.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from .real_data import course_members, iter_course_archive
from .replay import brier_log, split


def run(path):
    members = [name for name in course_members(path) if "2023.csv" in name]
    grouped = defaultdict(list)
    rows = 0
    for event in iter_course_archive(path, members):
        rows += 1
        if event.learner and event.item and event.attempt == 1:
            grouped[(event.learner, event.item)].append(event)
    # No unique source event ID exists in transformed tables. Exclude duplicate
    # learner/item rows rather than silently multiplying or merging them.
    excluded = Counter()
    events = []
    for group in grouped.values():
        if len(group) != 1:
            excluded["duplicate_learner_item"] += 1
        elif group[0].outcome is None:
            excluded["nonbinary_or_invalid_score"] += 1
        else:
            events.append(group[0])
    train = [e for e in events if split(e.learner) == "train"]
    test = [e for e in events if split(e.learner) == "test"]
    if not train or not test:
        raise ValueError("empty eligible training or test partition")
    items = defaultdict(lambda: [0, 0])
    for event in train:
        items[event.item][0] += event.outcome
        items[event.item][1] += 1
    base = (sum(e.outcome for e in train) + 1) / (len(train) + 2)
    neutral, pooled, item_score = [], [], []
    unseen = 0
    for event in test:
        s, n = items[event.item]
        unseen += n == 0
        neutral.append((0.5, event.outcome))
        pooled.append((base, event.outcome))
        item_score.append(((s + 10 * base) / (n + 10), event.outcome))
    return {
        "source": "university transformed course quizzes, 2023 only",
        "members": len(members),
        "source_rows": rows,
        "eligible_binary_rows": len(events),
        "train_rows": len(train),
        "test_rows": len(test),
        "test_learner_quiz_ids": len({e.learner for e in test}),
        "test_new_items": unseen,
        "excluded": dict(excluded),
        "metrics": {"neutral": brier_log(neutral), "global": brier_log(pooled), "shrunk_item": brier_log(item_score)},
        "limitations": [
            "static first recorded quiz attempt only; no verified first answer or help status",
            "no timestamp or cross-file learner linkage established",
            (
                "member-scoped learner IDs can represent the same person"
                " in multiple partitions; cross-quiz independence is not"
                " established"
            ),
            (
                "final partial points and invalid sentinel scores are ex"
                "cluded; conditioning on score biases the binary sample"
            ),
            "response-rate prior is not ability-adjusted IRT and no policy effect is measured",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.archive)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
