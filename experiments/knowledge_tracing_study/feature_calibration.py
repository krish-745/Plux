"""Low-cost, research-only cold-item prior from observed FORGET-SE sequence IDs.

No question text or content source is supplied. sequence_id is an observed context
category, not a verified skill or intrinsic item attribute. This is a smoothed
response-rate prior on a logit scale, not an ability-adjusted IRT calibration.
See https://proceedings.mlr.press/v264/sharpnack25a.html for explanatory IRT.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .forget_se import load
from .replay import brier_log, sequences, split


def item_split(item, seed="funda-cold-item-1"):
    """Assign an item globally, independent of its labels and learners."""
    digest = hashlib.sha256(f"{seed}:{item}".encode()).digest()
    return "test" if int.from_bytes(digest[:8], "big") % 100 < 20 else "train"


def difficulty(p):
    return math.log((1 - p) / p)


@dataclass(frozen=True)
class FeaturePrior:
    global_probability: float
    sequence_probabilities: dict
    sequence_counts: dict

    def probability(self, sequence):
        return self.sequence_probabilities.get(sequence, self.global_probability)

    def explain(self, sequence):
        p = self.probability(sequence)
        return {
            "sequence_id": sequence,
            "training_responses": self.sequence_counts.get(sequence, 0),
            "fallback": sequence not in self.sequence_probabilities,
            "probability": p,
            "difficulty": difficulty(p),
        }


def fit(events, *, strength=20.0):
    """Fit only supplied (sequence_id, binary outcome) training observations.

    A Beta(1,1) global prior prevents infinite logits; each category is shrunk
    toward the global training rate with a fixed, predeclared pseudo-count.
    """
    if not math.isfinite(strength) or strength <= 0:
        raise ValueError("strength must be finite and positive")
    totals = defaultdict(lambda: [0, 0])
    for sequence, y in events:
        if not sequence or y not in (0, 1):
            raise ValueError("sequence and binary outcome required")
        totals[sequence][0] += y
        totals[sequence][1] += 1
    n = sum(v[1] for v in totals.values())
    if not n:
        raise ValueError("no training observations")
    p = (sum(v[0] for v in totals.values()) + 1) / (n + 2)
    return FeaturePrior(
        p,
        {s: (success + strength * p) / (count + strength) for s, (success, count) in totals.items()},
        {s: count for s, (_, count) in totals.items()},
    )


def evaluate(events, *, strength=20.0):
    """Disjoint item and learner split; never fit or update on held-out labels."""
    data, exclusions = sequences(events)
    train, test = [], []
    for (learner, _), rows in data.items():
        for event in rows:
            if split(learner) == "train" and item_split(event.item) == "train":
                train.append(event)
            elif split(learner) == "test" and item_split(event.item) == "test":
                test.append(event)
    if not train or not test:
        raise ValueError("split must contain training and cold-item test observations")
    prior = fit(((e.skill, e.binary_outcome) for e in train), strength=strength)
    predictions = {"neutral": [], "global": [], "sequence": []}
    unseen = 0
    for event in test:
        y = event.binary_outcome
        unseen += event.skill not in prior.sequence_probabilities
        for name, p in (
            ("neutral", 0.5),
            ("global", prior.global_probability),
            ("sequence", prior.probability(event.skill)),
        ):
            predictions[name].append((p, y))
    return {
        "split": "independent deterministic learner and global item hashes; train/train vs test/test",
        "training_observations": len(train),
        "training_items": len({e.item for e in train}),
        "training_learners": len({e.learner for e in train}),
        "test_observations": len(test),
        "test_items": len({e.item for e in test}),
        "test_learners": len({e.learner for e in test}),
        "test_unseen_sequence_observations": unseen,
        "training_sequence_counts": dict(sorted(prior.sequence_counts.items())),
        "global_probability": prior.global_probability,
        "smoothing_strength": strength,
        "metrics": {name: brier_log(rows) for name, rows in predictions.items()},
        "excluded": exclusions,
        "limitations": [
            (
                "No question text or content source is supplied; sequenc"
                "e_id is an observed context category, not a verified sk"
                "ill or item feature."
            ),
            (
                "Response-rate logits are not ability-adjusted item diff"
                "iculty; selection and learner composition may confound "
                "them."
            ),
            "Only train-learner/train-item labels fit priors; test uses held-out learners and items without updates.",
            (
                "Sequence metadata at deployment and source ordering, fi"
                "rst attempts, assistance and scoring semantics are unve"
                "rified."
            ),
            "One fixed split and smoothing strength; observational prediction is not causal validation.",
        ],
    }


def run(path):
    result = evaluate(load(path))
    result["dataset_sha256"] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.forget_se)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
