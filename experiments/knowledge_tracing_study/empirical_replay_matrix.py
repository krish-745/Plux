"""Fixed-log sensitivity matrix on artificial orderings of synthetic FORGET-SE bags.

The empirical generator is fitted exclusively on real training learners. Separate
synthetic learners supply item calibration, model fitting, and evaluation. Order is
randomly invented; this benchmark does not identify chronological or policy effects.
"""

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from . import empirical_world, forget_se, structured_empirical
from .item_calibration import fit
from .predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts
from .predictors_extra import fit_bkt
from .replay import brier_log


def _seed(seed, label):
    return int.from_bytes(hashlib.sha256(f"{seed}:{label}".encode()).digest()[:16], "big")


def make_histories(world, count, seed, partition):
    """Draw an independent population and invent a reproducible order per bag."""
    events = world.generate(count, _seed(seed, partition + ":generation"))
    bags = defaultdict(list)
    for event in events:
        bags[event.learner].append(event)
    histories = {}
    excluded = 0
    for learner, bag in sorted(bags.items()):
        # Canonicalize before shuffling: generator iteration order is not evidence.
        bag.sort(key=lambda e: (e.item, e.skill, e.score))
        random.Random(_seed(seed, partition + ":order:" + learner)).shuffle(bag)
        for e in bag:
            if e.binary_outcome is None:
                excluded += 1
                continue
            key = (partition + ":" + learner, e.skill)
            histories.setdefault(key, []).append((e.item, e.binary_outcome))
    return histories, excluded


def run(path, seed=4, train_learners=200, development_learners=100, test_learners=100, generator="independent"):
    source = Path(path)
    # Do not fit on, inspect outcomes from, or emit identifiers of real holdouts.
    training = [e for e in forget_se.load(source) if empirical_world.split(e.learner) == "train"]
    if generator == "independent":
        world = empirical_world.EmpiricalWorld(training)
    elif generator == "structured":
        world = structured_empirical.StructuredEmpirical(training)
    else:
        raise ValueError("unknown empirical generator")
    populations = {}
    excluded = {}
    for part, count in (("train", train_learners), ("development", development_learners), ("test", test_learners)):
        populations[part], excluded[part] = make_histories(world, count, seed, part)
        if not populations[part]:
            raise ValueError(f"no binary synthetic observations in {part}")
    train = [(learner, item, y) for (learner, _), history in populations["train"].items() for item, y in history]
    estimate = fit(train, version="synthetic-train-1pl")
    counts = defaultdict(lambda: [0, 0])
    for _, item, y in train:
        counts[item][0] += y
        counts[item][1] += 1

    def raw(item):
        successes, total = counts.get(item, (0, 0))
        p = (successes + 10) / (total + 20)
        return -math.log(p / (1 - p))

    calibrations = {
        "neutral": lambda _: 0.0,
        "raw_shrunk": raw,
        "joint_1pl": lambda item: estimate.difficulty.get(item, 0.0),
    }
    results, parameters = [], {}
    for calibration, difficulty in calibrations.items():
        for guess in (0.0, 0.25):
            development = [
                [(difficulty(item), guess, y) for item, y in history] for history in populations["development"].values()
            ]
            pfa, lkt, bkt = fit_counts(development), fit_counts(development, recent=True), fit_bkt(development)
            key = f"{calibration}/guess_{guess:g}"
            parameters[key] = {"pfa": pfa, "lkt": lkt, "bkt": bkt}
            scores = defaultdict(list)
            for history in populations["test"].values():
                models = {
                    "pfa": Counts(pfa),
                    "lkt": Counts(lkt, True),
                    "grid_irt": GridIRT(),
                    "laplace_v055": LaplaceIRT(0.55),
                    "laplace_v1": LaplaceIRT(1),
                    "fast_elo": Elo(True),
                    "bkt_default": BKT(),
                    "bkt_fitted": BKT(*bkt),
                }
                for item, y in history:
                    d = difficulty(item)
                    for name, model in models.items():
                        prediction = model.predict(d, guess)
                        scores[name].append((prediction, y))
                        if isinstance(model, Counts):
                            model.observe(y)
                        else:
                            model.observe(y, d, guess)
            results.extend(
                {"calibration_and_floor": key, "predictor": name, **brier_log(values)}
                for name, values in sorted(scores.items())
            )
    return {
        "status": "synthetic fixed-log sensitivity benchmark; artificial shuffled order; no causal policy claim",
        "seed": seed,
        "generator": generator,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "counts": {
            part: {
                "requested_learners": count,
                "learners_with_binary_events": len({u for u, _ in populations[part]}),
                "binary_events": sum(map(len, populations[part].values())),
                "excluded_partial_scores": excluded[part],
            }
            for part, count in (
                ("train", train_learners),
                ("development", development_learners),
                ("test", test_learners),
            )
        },
        "development_parameters": parameters,
        "results": results,
        "limitations": [
            "All ordering is seeded and artificial; no chronology, time gaps, learning or forgetting is established.",
            "Synthetic populations are independent draws from a generator fitted only on real training learners.",
            "Generator uses unordered total pair exposure; learner-level dependence is imperfect or absent.",
            "Partial scores are excluded; item meaning, assistance and first-answer status are unknown.",
            (
                "Guessing floors are sensitivity assumptions; calibratio"
                "n and fitted model parameters use separate synthetic po"
                "pulations."
            ),
            (
                "Fixed observed synthetic logs support prediction compar"
                "isons only, not causal policy evaluation or mastery cla"
                "ims."
            ),
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument("--train-learners", type=int, default=200)
    parser.add_argument("--development-learners", type=int, default=100)
    parser.add_argument("--test-learners", type=int, default=100)
    parser.add_argument("--generator", choices=("independent", "structured"), default="independent")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = run(
        args.forget_se, args.seed, args.train_learners, args.development_learners, args.test_learners, args.generator
    )
    Path(args.output).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"arms": len(report["results"]), "counts": report["counts"]}, indent=2))


if __name__ == "__main__":
    main()
