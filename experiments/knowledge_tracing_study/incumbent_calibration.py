"""Replay the Prototype 2 batch item-update math on an isolated real-data partition.

Run with the project's .venv (Prototype 2 imports its Postgres driver). This is
not a database job and never reads or updates deployed item versions.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from experiments.prototype_2 import belief, calibrate
from experiments.prototype_2.config import Config

from . import calibration_3pl
from .forget_se import load
from .item_calibration import fit
from .predictors import GridIRT
from .replay import brier_log, sequences, split


def run(path):
    sequences_by_skill, excluded = sequences(load(path))
    cfg = Config()
    by_item = defaultdict(list)
    data = []
    for (learner, _), events in sequences_by_skill.items():
        if split(learner) != "train":
            continue
        theta, var = 0.0, 1.0
        for event in events:
            y = event.binary_outcome
            data.append((learner, event.item, y))
            # Neutral, frozen b=0 on this one batch, guessing unknown.
            by_item[event.item].append(calibrate.Answer(theta, var, y, 1.0, 1.0, 0.0))
            update = belief.update(theta, var, y, 1.0, 1.0, 0.0, 0.0, cfg)
            theta, var = update.theta, update.var
    if not data:
        raise ValueError("no training data")
    fit1 = fit(data, version="research-1pl")
    seed = dict.fromkeys(by_item, 0.0)
    batch = {}
    for item, answers in by_item.items():
        b, v = calibrate.item_update(0.0, cfg.item_var0, answers, cfg)
        batch[item] = (b, v, len(answers))
    anchored, anchor_shift = calibrate.anchor(batch, seed)
    priors = {item: calibration_3pl.ItemPrior(0.0, cfg.item_var0, 0.0, 1.0, 0.0) for item in by_item}
    observations = [
        calibration_3pl.Answer(item, answer.theta, answer.var, int(answer.y), answer.w)
        for item, answers in by_item.items()
        for answer in answers
    ]
    threepl = calibration_3pl.fit(observations, priors, prior_version="neutral-v0", version="3pl-v1")
    model_scores = defaultdict(list)
    for (learner, _), events in sequences_by_skill.items():
        if split(learner) != "test":
            continue
        states = {name: GridIRT() for name in ("neutral", "prototype_batch", "joint_1pl", "fixed_3pl_map")}
        for event in events:
            y = event.binary_outcome
            item_params = {
                "neutral": 0.0,
                "prototype_batch": anchored.get(event.item, (0.0,))[0],
                "joint_1pl": fit1.difficulty.get(event.item, 0.0),
                "fixed_3pl_map": threepl.items[event.item].difficulty if event.item in threepl.items else 0.0,
            }
            for name, state in states.items():
                b = item_params[name]
                model_scores[name].append((state.predict(b), y))
                state.observe(y, b)
    return {
        "training_events": len(data),
        "training_items": len(by_item),
        "anchor_shift": anchor_shift,
        "one_batch_only": True,
        "metrics": {k: brier_log(v) for k, v in model_scores.items()},
        "limitations": [
            "Prototype 2 pure calibration math, not a reproduction of production snapshots or cadence",
            "neutral initialization and no guessing or hints are experimental assumptions",
            "numeric source event ordering and answer semantics remain unverified",
            "retrospective real-response prediction, not causal learning",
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
