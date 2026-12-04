"""PFA repeatable learner-held-out replay of ASSISTments composite scores."""

import argparse
import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from ..forget_se import Event
from ..temporal_real_followup import load_sample
from .benchmark import evaluate


def convert(records):
    """Exclude overlapping events globally; do not infer concurrent response order."""
    sequences = defaultdict(list)
    stats = {"eligible_events": 0, "excluded_overlapping": 0}
    for learner, events in records.items():
        end_of_previous = None
        for index, (start, end, _event_id, item, skill, score) in enumerate(sorted(events)):
            if end_of_previous is not None and start <= end_of_previous:
                stats["excluded_overlapping"] += 1
                end_of_previous = max(end, end_of_previous)
                continue
            end_of_previous = end
            stats["eligible_events"] += 1
            sequences[(learner, skill)].append(Event(index, learner, item, skill, index, Decimal(score)))
    return dict(sequences), stats


def run(archive, modulus=200, bootstrap=500):
    records, counts = load_sample(archive, modulus)
    histories, eligibility = convert(records)
    digest = hashlib.sha256()
    with Path(archive).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return {
        "source_sha256": digest.hexdigest(),
        "sample_modulus": modulus,
        "source_counts": counts,
        "eligibility": eligibility,
        "evaluation": evaluate(histories, bootstrap=bootstrap),
        "limitations": [
            "Outcome is recorded score==1 versus lower, a composite of correctness, hints and scoring.",
            "Exclusion of overlapping events and duplicate IDs changes population; "
            "sampled learners may not represent all students.",
            "Timestamps and score semantics are not independently verified; course and mastery labels unavailable.",
            "Skill and item hash partitions and model-selection settings are exploratory, not prospective.",
            "Predictive evaluation is not a comparison of alternative teaching policies or learning.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--modulus", type=int, default=200)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(run(args.archive, args.modulus), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
