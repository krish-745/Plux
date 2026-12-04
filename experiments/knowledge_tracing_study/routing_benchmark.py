"""Paired matched-opportunity routing smoke test in independent toy worlds."""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from . import worlds
from .predictors import Counts, GridIRT, fit_counts
from .predictors_extra import DiagnosticIRT


def item_bank(seed, count=36):
    if count < 2:
        raise ValueError("bank must contain at least two items")
    rng = random.Random(seed)
    items = []
    for n in range(count):
        hidden = rng.uniform(0.1, 0.9)
        # Deliberately independent noisy author labels: never expose hidden demand.
        authored = rng.uniform(-1.5, 1.5)
        items.append((worlds.Item(f"q{n:03}", "skill", f"f{n % 6}", hidden), authored))
    return items


def fit_development(seed, count=120, steps=16):
    bank = item_bank(seed + 100)
    histories = []
    for learner in range(count):
        rng = random.Random(seed * 10000 + learner)
        family = ("continuous", "competency", "memorizer", "no_learning")[learner % 4]
        world = worlds.World(family, seed + 100, f"dev-{learner}", {"skill": rng.random()})
        choices = list(bank)
        rng.shuffle(choices)
        history = []
        for index, (item, authored) in enumerate(choices[:steps]):
            event, _ = world.step(worlds.Action(item, index, f"event-{index}"))
            history.append((authored, 0.0, int(event.first_correct)))
        histories.append(history)
    return fit_counts(histories), fit_counts(histories, recent=True)


def run(seed=19, learners=120, steps=16):
    if learners < 4 or steps < 1 or steps > 36:
        raise ValueError("invalid learners or steps")
    pfa, lkt = fit_development(seed)
    # Development and test use different item bank and learner IDs.
    bank = item_bank(seed + 200)
    observations = defaultdict(list)
    details = defaultdict(list)
    for learner in range(learners):
        rng = random.Random(seed * 20000 + learner)
        strength = rng.random()
        family = ("continuous", "competency", "memorizer", "no_learning")[learner % 4]
        for name in ("fixed", "pfa", "lkt_recency", "grid_irt", "grid_information"):
            world = worlds.World(family, seed, f"test-{learner}", {"skill": strength})
            model = {
                "fixed": None,
                "pfa": Counts(pfa),
                "lkt_recency": Counts(lkt, True),
                "grid_irt": GridIRT(),
                "grid_information": DiagnosticIRT(),
            }[name]
            candidates = list(bank)
            for index in range(steps):
                if model is None:
                    choice = 0
                elif name == "grid_information":
                    choice = min(
                        range(len(candidates)),
                        key=lambda i: (-model.information_gain(candidates[i][1]), candidates[i][0].id),
                    )
                else:
                    choice = min(
                        range(len(candidates)),
                        key=lambda i: (abs(model.predict(candidates[i][1], 0) - 0.7), candidates[i][0].id),
                    )
                item, authored = candidates.pop(choice)
                event, _truth = world.step(worlds.Action(item, index, f"slot-{index}"))
                if isinstance(model, Counts):
                    model.observe(int(event.first_correct))
                elif model is not None:
                    model.observe(int(event.first_correct), authored, 0.0)
            # Same fresh transfer items for each arm; probes do not alter state.
            assessments = []
            for q in range(6):
                fresh = worlds.Item(f"transfer-{q}", "skill", f"transfer-family-{q % 2}", 0.5)
                event, truth = world.probe(worlds.Action(fresh, steps + 7, f"probe-{q}", practice=False))
                assessments.append((int(event.first_correct), truth.success_probability))
            observations[name].append(mean(x[0] for x in assessments))
            details[name].append(mean(x[1] for x in assessments))
    paired = {
        name: mean(x - y for x, y in zip(values, observations["fixed"], strict=False))
        for name, values in observations.items()
        if name != "fixed"
    }
    boot = random.Random(seed + 918)
    samples = {name: [] for name in paired}
    for _ in range(1000):
        indices = [boot.randrange(learners) for _ in range(learners)]
        for name in paired:
            samples[name].append(mean(observations[name][i] - observations["fixed"][i] for i in indices))
    confidence = {name: [sorted(values)[25], sorted(values)[975]] for name, values in samples.items()}
    return {
        "seed": seed,
        "learners": learners,
        "study_actions_each": steps,
        "practice_action_cost": 1,
        "common_fresh_assessment_items": 6,
        "mean_assessment_accuracy": {k: mean(v) for k, v in observations.items()},
        "mean_assessment_response_probability": {k: mean(v) for k, v in details.items()},
        "paired_difference_vs_fixed": paired,
        "paired_difference_vs_fixed_bootstrap_95": confidence,
        "limitations": [
            "uncalibrated synthetic worlds; no real causal or transfer claim",
            "each action costs one arbitrary unit; no variable question times",
            "illustrative target .7 and intentionally weak author labels",
            "no preregistered thresholds or multicourse holdout; bootstrap covers sampled learners only",
            "proof and review policies are not varied in this isolated practice comparison",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=19)
    parser.add_argument("--learners", type=int, default=120)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = run(args.seed, args.learners)
    Path(args.output).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
