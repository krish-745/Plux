"""Exploratory FORGET-SE pre-answer replay; time order is explicitly provisional."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import random
from pathlib import Path

from .forget_se import load
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import fit_bkt


def split(learner, seed="funda-kt-1"):
    value = int.from_bytes(hashlib.sha256(f"{seed}:{learner}".encode()).digest()[:8], "big") % 100
    return "train" if value < 60 else "development" if value < 80 else "test"


def sequences(events):
    """Exclude partial outcomes, repeats, and simultaneous learner events (unknown order).

    Ascending numeric log_id is only a provisional chronology, not a validated time scale.
    """
    grouped = collections.defaultdict(list)
    for event in events:
        grouped[event.learner].append(event)
    result = {}
    excluded = collections.Counter()
    for learner, rows in grouped.items():
        timestamps = collections.Counter(e.source_order_token for e in rows)
        seen = set()
        for e in sorted(rows, key=lambda x: (x.source_order_token, x.source_row)):
            repeated = e.item in seen
            seen.add(e.item)
            if timestamps[e.source_order_token] > 1:
                excluded["tied_order"] += 1
            elif repeated:
                excluded["repeated_item"] += 1
            elif e.binary_outcome is None:
                excluded["partial_score"] += 1
            else:
                result.setdefault((learner, e.skill), []).append(e)
    return result, dict(excluded)


def brier_log(rows):
    n = len(rows)
    if not n:
        return {"n": 0, "brier": None, "log_loss": None}
    return {
        "n": n,
        "brier": sum((p - y) ** 2 for p, y in rows) / n,
        "log_loss": -sum(y * math.log(max(p, 1e-12)) + (1 - y) * math.log(max(1 - p, 1e-12)) for p, y in rows) / n,
    }


def paired_brier_intervals(clusters, reference="grid_irt", draws=1000, seed=31):
    """Resample whole learners, preserving paired model predictions."""
    learners = sorted(clusters)
    if not learners:
        return {}
    rng = random.Random(seed)
    names = sorted(clusters[learners[0]])
    out = {}
    for name in names:
        if name == reference:
            continue
        differences = []
        for _ in range(draws):
            sampled = [rng.choice(learners) for _ in learners]
            delta = [
                a - b
                for learner in sampled
                for a, b in zip(clusters[learner][name], clusters[learner][reference], strict=True)
            ]
            differences.append(sum(delta) / len(delta))
        differences.sort()
        out[name] = {
            "reference": reference,
            "lower_95": differences[int(draws * 0.025)],
            "upper_95": differences[min(draws - 1, int(draws * 0.975))],
        }
    return out


def run(path):
    sequences_by_skill, excluded = sequences(load(path))
    # Item frequency estimates are training-only, shrunk to the neutral prior.
    counts = collections.defaultdict(lambda: [0, 0])
    for (learner, _), seq in sequences_by_skill.items():
        if split(learner) == "train":
            for event in seq:
                counts[event.item][0] += event.binary_outcome
                counts[event.item][1] += 1

    def item_difficulty(item):
        successes, total = counts[item]
        p = (successes + 10) / (total + 20)
        return -math.log(p / (1 - p))

    # No format information is supplied; zero guess is an explicit modelling assumption,
    # not evidence that guessing is absent.
    histories = [
        [(item_difficulty(e.item), 0.0, e.binary_outcome) for e in seq]
        for (learner, _), seq in sequences_by_skill.items()
        if split(learner) == "development"
    ]
    pfa = fit_counts(histories, recent=False)
    lkt = fit_counts(histories, recent=True)
    bkt_fitted = fit_bkt(histories)
    scores = collections.defaultdict(list)
    horizons = collections.defaultdict(lambda: collections.defaultdict(list))
    clusters = collections.defaultdict(lambda: collections.defaultdict(list))
    for (learner, _), seq in sequences_by_skill.items():
        if split(learner) != "test":
            continue
        models = {
            "pfa": Counts(pfa),
            "lkt_recency": Counts(lkt, True),
            "grid_irt": GridIRT(),
            "laplace_v055": LaplaceIRT(0.55),
            "laplace_v1": LaplaceIRT(1.0),
            "fast_elo": Elo(),
            "bkt": BKT(),
            "bkt_fitted": BKT(*bkt_fitted),
        }
        for index, event in enumerate(seq):
            d, y = item_difficulty(event.item), event.binary_outcome
            for name, model in models.items():
                p = model.predict(d, 0)
                scores[name].append((p, y))
                horizons[str(index + 1)][name].append((p, y))
                clusters[learner][name].append((p - y) ** 2)
                if isinstance(model, Counts):
                    model.observe(y)
                else:
                    model.observe(y, d, 0)
    return {
        "status": "exploratory; log_id ordering and score semantics unverified",
        "split": "sha256 learner split: 60% item calibration, 20% model fitting, 20% test",
        "excluded": excluded,
        "test_learners": len(clusters),
        "coefficients": {"pfa": pfa, "lkt_recency": lkt, "bkt_fitted": bkt_fitted},
        "metrics": {name: brier_log(rows) for name, rows in scores.items()},
        "per_skill_attempt": {
            n: {name: brier_log(rows) for name, rows in methods.items()} for n, methods in horizons.items()
        },
        "paired_brier_intervals": paired_brier_intervals(clusters),
        "limitations": [
            "not a policy comparison",
            "no independent mastery truth",
            "item difficulty is a shrunken raw proportion, not ability-adjusted IRT",
            "unverified numeric ordering; score and assistance semantics unknown",
            (
                "default BKT and Elo are untuned controls; fitted BKT us"
                "es development learners only; no format-specific guessi"
                "ng"
            ),
            (
                "Laplace arms use prototype belief math with experimenta"
                "l starting variances, not the full prototype engine"
            ),
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.forget_se)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
