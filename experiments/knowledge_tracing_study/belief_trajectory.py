"""Held-out, pre-answer model trajectories for provisional FORGET-SE histories.

This measures recorded-answer forecasts, not mastery or policy effects. Each
model sees the same eligible event before it observes that event's response.
"""

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from .forget_se import load
from .item_calibration import fit
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import fit_bkt
from .replay import sequences, split


def belief(model):
    """Return a model's own state summary; scales differ across model families."""
    if isinstance(model, GridIRT):
        mean = float(model.points @ model.mass)
        return {"mean": mean, "variance": float(((model.points - mean) ** 2) @ model.mass)}
    if isinstance(model, LaplaceIRT):
        return {"mean": model.theta, "variance": model.variance}
    if isinstance(model, Elo):
        return {"rating": model.rating}
    if isinstance(model, BKT):
        return {"state_probability": model.p}
    return {"successes": model.wins, "failures": model.losses, "recency": model.trace}


def evaluate(histories, *, bootstrap_draws=500, telemetry_path=None):
    """Calibration/train, predictor fitting/dev, test learners strictly separated."""
    if bootstrap_draws < 2:
        raise ValueError("at least two bootstrap draws required")
    train = [(u, e.item, e.binary_outcome) for (u, _), seq in histories.items() if split(u) == "train" for e in seq]
    if not train:
        raise ValueError("empty calibration split")
    item_model = fit(train, version="trajectory-train-1pl")

    def difficulty(item):
        return item_model.difficulty.get(item, 0.0)

    dev = [
        [(difficulty(e.item), 0.0, e.binary_outcome) for e in seq]
        for (u, _), seq in histories.items()
        if split(u) == "development"
    ]
    if not dev:
        raise ValueError("empty development split")
    pfa, lkt, bkt = fit_counts(dev), fit_counts(dev, recent=True), fit_bkt(dev)
    records = []
    for (u, skill), seq in sorted(histories.items()):
        if split(u) != "test":
            continue
        models = {
            "pfa": Counts(pfa),
            "lkt": Counts(lkt, True),
            "grid_irt": GridIRT(),
            "laplace_v055": LaplaceIRT(0.55),
            "laplace_v1": LaplaceIRT(1),
            "elo": Elo(),
            "bkt_fitted": BKT(*bkt),
        }
        for index, event in enumerate(seq):
            d, y = difficulty(event.item), event.binary_outcome
            for name, model in models.items():
                before = belief(model)
                p = model.predict(d, 0.0)
                if isinstance(model, Counts):
                    model.observe(y)
                else:
                    model.observe(y, d, 0.0)
                records.append(
                    {
                        "learner": u,
                        "skill": skill,
                        "item": event.item,
                        "difficulty": d,
                        "index": index,
                        "model": name,
                        "prediction": p,
                        "outcome": y,
                        "pre_state": before,
                        "post_state": belief(model),
                    }
                )
    if not records:
        raise ValueError("empty test split")
    if telemetry_path is not None:
        # Pseudonyms support paired analysis but are not a privacy guarantee.
        with Path(telemetry_path).open("w", encoding="utf8") as file:
            for row in records:
                out = dict(row)
                for key in ("learner", "skill", "item"):
                    out[key] = hashlib.sha256(f"trajectory-v1:{key}:{row[key]}".encode()).hexdigest()
                file.write(json.dumps(out, allow_nan=False) + "\n")
    buckets = defaultdict(list)
    for row in records:
        buckets[(row["model"], row["index"])].append(row)
    result = []
    for (model, index), group in sorted(buckets.items()):
        ys = [r["outcome"] for r in group]
        ps = [r["prediction"] for r in group]
        n = len(group)
        result.append(
            {
                "model": model,
                "prior_answers": index,
                "events": n,
                "learners": len({r["learner"] for r in group}),
                "observed_rate": sum(ys) / n,
                "mean_prediction": sum(ps) / n,
                "brier": sum((p - y) ** 2 for p, y in zip(ps, ys, strict=True)) / n,
                "log_loss": -sum(
                    y * math.log(max(p, 1e-12)) + (1 - y) * math.log(max(1 - p, 1e-12))
                    for p, y in zip(ps, ys, strict=True)
                )
                / n,
            }
        )
    grouped = defaultdict(lambda: defaultdict(list))
    for row in records:
        grouped[row["learner"]][row["model"]].append((row["prediction"] - row["outcome"]) ** 2)
    learners = sorted(grouped)
    rng = random.Random(8217)
    names = sorted(grouped[learners[0]])
    paired = {name: [] for name in names if name != "grid_irt"}
    for _ in range(bootstrap_draws):
        sampled = rng.choices(learners, k=len(learners))
        for name in paired:
            difference = [a - b for u in sampled for a, b in zip(grouped[u][name], grouped[u]["grid_irt"], strict=True)]
            paired[name].append(sum(difference) / len(difference))
    intervals = {}
    for name, values in paired.items():
        values.sort()
        intervals[name] = [values[int(0.025 * (len(values) - 1))], values[int(0.975 * (len(values) - 1))]]
    return {
        "test_learners": len(learners),
        "test_events": len(records) // len(names),
        "test_sequences": len({(r["learner"], r["skill"]) for r in records}),
        "calibration_events": len(train),
        "calibrated_items": len(item_model.difficulty),
        "development_sequences": len(dev),
        "models": names,
        "by_prior_answers": result,
        "paired_brier_difference_vs_grid_95": intervals,
        "bootstrap_draws": bootstrap_draws,
        "development_parameters": {"pfa": pfa, "lkt": lkt, "bkt": bkt},
        "limitations": [
            "Numeric source order, scoring, help and independent first attempts remain unverified.",
            "Learner split does not establish cross-learner chronological separation of item calibration.",
            "Late-answer strata select surviving sequences; compare denominators before interpreting.",
            "Grid/Laplace uncertainty is internal model uncertainty, not verified true-skill coverage.",
            "Paired bootstrap resamples learners conditional on fitted models; multiple comparisons exploratory.",
            "Optional event telemetry uses deterministic pseudonyms; it is not anonymized or safe for public release.",
        ],
    }


def run(path, bootstrap_draws=500, telemetry_path=None):
    path = Path(path)
    histories, excluded = sequences(load(path))
    return {
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "exclusions": excluded,
        "evaluation": evaluate(histories, bootstrap_draws=bootstrap_draws, telemetry_path=telemetry_path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap", type=int, default=500)
    parser.add_argument("--telemetry", help="optional local path for pseudonymized event-level JSONL")
    args = parser.parse_args()
    if args.bootstrap < 2:
        parser.error("bootstrap must be at least 2")
    Path(args.output).write_text(
        json.dumps(run(args.forget_se, args.bootstrap, args.telemetry), indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
