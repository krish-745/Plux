"""Exploratory fixed-log predictor-by-item-calibration matrix on FORGET-SE.

The common event history is held fixed. Missing format, timing and assistance
cannot be reconstructed, so the two guessing floors are sensitivity assumptions.
This matrix measures forecasts, not counterfactual teaching or certification.
"""

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from .forget_se import load
from .item_calibration import fit
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import fit_bkt
from .replay import brier_log, sequences, split


def run(path):
    source = Path(path)
    histories, excluded = sequences(load(source))
    train = [
        (learner, e.item, e.binary_outcome)
        for (learner, _), seq in histories.items()
        if split(learner) == "train"
        for e in seq
    ]
    if not train:
        raise ValueError("no calibration observations")
    estimate = fit(train, version="real-matrix-train-1pl")
    counts = defaultdict(lambda: [0, 0])
    for _, item, y in train:
        counts[item][0] += y
        counts[item][1] += 1

    def raw(item):
        s, n = counts[item]
        p = (s + 10) / (n + 20)
        return -math.log(p / (1 - p))

    calibrations = {
        "neutral": lambda _: 0.0,
        "raw_shrunk": raw,
        "joint_1pl": lambda item: estimate.difficulty.get(item, 0.0),
    }
    scores = defaultdict(list)
    fit_params = {}
    denominators = {
        "test_learners": len({u for (u, _) in histories if split(u) == "test"}),
        "calibration_events": len(train),
        "excluded": excluded,
    }
    for calibration_name, difficulty in calibrations.items():
        for guess in (0.0, 0.25):
            development = [
                [(difficulty(e.item), guess, e.binary_outcome) for e in seq]
                for (learner, _), seq in histories.items()
                if split(learner) == "development"
            ]
            pfa = fit_counts(development)
            lkt = fit_counts(development, recent=True)
            bkt = fit_bkt(development)
            key = f"{calibration_name}/guess_{guess:g}"
            fit_params[key] = {"pfa": pfa, "lkt": lkt, "bkt": bkt}
            for (learner, _), seq in histories.items():
                if split(learner) != "test":
                    continue
                models = {
                    "pfa": Counts(pfa),
                    "lkt": Counts(lkt, True),
                    "grid_irt": GridIRT(),
                    "laplace_v055": LaplaceIRT(0.55),
                    "laplace_v1": LaplaceIRT(1.0),
                    "fast_elo": Elo(True),
                    "bkt_default": BKT(),
                    "bkt_fitted": BKT(*bkt),
                }
                for event in seq:
                    d, y = difficulty(event.item), event.binary_outcome
                    for name, model in models.items():
                        p = model.predict(d, guess)
                        scores[(key, name)].append((p, y))
                        if isinstance(model, Counts):
                            model.observe(y)
                        else:
                            model.observe(y, d, guess)
    results = [
        {"calibration_and_floor": key, "predictor": model, **brier_log(values)}
        for (key, model), values in sorted(scores.items())
    ]
    return {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "status": "exploratory prediction matrix; no causal policy effect or mastery claim",
        "denominators": denominators,
        "development_parameters": fit_params,
        "results": results,
        "limitations": [
            "Numeric log ordering, first-answer status, and assistance are not verified.",
            "Guessing floors 0 and .25 are assumptions, not observed item format.",
            "Held-out learners are disjoint; most items are shared with the calibration split.",
            "BKT and Elo have different fixed assumptions; one split does not establish a winner.",
            "This is a factorial forecast comparison, not a replay of unobserved counterfactual actions.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.forget_se)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"arms": len(result["results"]), "denominators": result["denominators"]}, indent=2))


if __name__ == "__main__":
    main()
