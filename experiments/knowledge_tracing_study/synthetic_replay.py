"""Fixed-action synthetic prediction smoke benchmark, isolated from policy claims."""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from . import worlds
from .predictors import BKT, Counts, Elo, GridIRT, fit_counts
from .replay import brier_log, paired_brier_intervals


def generate(seed, learners=200, steps=12):
    if learners < 10 or steps < 1:
        raise ValueError("at least ten learners and one step required")
    rng = random.Random(seed)
    histories = []
    for number in range(learners):
        family = ("continuous", "competency", "memorizer", "no_learning")[number % 4]
        world = worlds.World(family, seed, str(number), {"s": rng.random()}, memory=rng.choice(("power", "mixture")))
        history = []
        for t in range(steps):
            difficulty = (0.2, 0.5, 0.8)[t % 3]
            item = worlds.Item(f"item-{t}", "s", f"family-{t % 4}", difficulty)
            event, _truth = world.step(worlds.Action(item, t, f"event-{t}"))
            # The learner-world difficulty is not exposed as an IRT parameter.
            history.append((0.0, 0.0, int(event.first_correct)))
        histories.append(history)
    return histories


def run(seed=4, learners=200, steps=12):
    histories = generate(seed, learners, steps)
    # Split before fitting; order interleaves the world families.
    train, test = histories[: int(0.6 * learners)], histories[int(0.8 * learners) :]
    coeff_pfa, coeff_lkt = fit_counts(train), fit_counts(train, recent=True)
    scores = defaultdict(list)
    clusters = defaultdict(lambda: defaultdict(list))
    for i, history in enumerate(test):
        models = {
            "pfa": Counts(coeff_pfa),
            "lkt_recency": Counts(coeff_lkt, True),
            "grid_irt": GridIRT(),
            "fast_elo": Elo(),
            "bkt": BKT(),
        }
        for difficulty, guess, outcome in history:
            for name, model in models.items():
                prediction = model.predict(difficulty, guess)
                scores[name].append((prediction, outcome))
                clusters[i][name].append((prediction - outcome) ** 2)
                if isinstance(model, Counts):
                    model.observe(outcome)
                else:
                    model.observe(outcome, difficulty, guess)
    return {
        "seed": seed,
        "learners": learners,
        "steps": steps,
        "metrics": {name: brier_log(values) for name, values in scores.items()},
        "paired_brier_intervals": paired_brier_intervals(clusters),
        "limitations": [
            "hand-specified uncalibrated toy worlds; no real-world fidelity established",
            "fixed item sequence and unequal item difficulty; no policy comparison",
            "guess floors and item difficulty use neutral assumptions",
            "single seed and no held-out world families; not a final benchmark",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument("--learners", type=int, default=200)
    parser.add_argument("--steps", type=int, default=12)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.seed, args.learners, args.steps)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
