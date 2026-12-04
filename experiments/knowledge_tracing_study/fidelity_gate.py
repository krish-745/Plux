"""Development-fixed distribution checks for observational synthetic generators.

Thresholds are frozen from training/development differences before the held-out
test is examined. Passing these limited checks is necessary, not sufficient, for
simulation fidelity and cannot validate causal interventions or time behavior.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from . import empirical_world, fidelity, forget_se, structured_empirical


def distances(reference, candidate):
    result = fidelity.compare(fidelity.summarize(reference), fidelity.summarize(candidate))
    return {
        "score_category_tv": result["score_category_total_variation"],
        "learner_success_w1": result["learner_wasserstein"]["binary_success_rate_per_learner"]["distance"],
        "repeat_fraction_w1": result["learner_wasserstein"]["repeated_item_fraction"]["distance"],
        "events_per_learner_w1": result["learner_wasserstein"]["events_per_learner"]["distance"],
    }


def run(path, seeds=(11, 12, 13), generator_name="independent"):
    groups = defaultdict(list)
    for event in forget_se.load(path):
        groups[empirical_world.split(event.learner)].append(event)
    if any(not groups[k] for k in ("train", "development", "test")):
        raise ValueError("training, development and test learner partitions are required")
    if len(seeds) < 3 or len(set(seeds)) != len(seeds):
        raise ValueError("at least three distinct seeds required")
    # The minimum tolerances are explicit sensitivity settings, not estimates of
    # scientific equivalence; the multiplier reflects observed real variation.
    floors = {
        "score_category_tv": 0.03,
        "learner_success_w1": 0.03,
        "repeat_fraction_w1": 0.03,
        "events_per_learner_w1": 3.0,
    }
    real_reference = distances(groups["development"], groups["train"])
    thresholds = {name: max(floors[name], 2 * value) for name, value in real_reference.items()}
    if generator_name == "independent":
        generator = empirical_world.EmpiricalWorld(groups["train"])
    elif generator_name == "structured":
        generator = structured_empirical.StructuredEmpirical(groups["train"])
    else:
        raise ValueError("unknown empirical generator")
    test_count = len({e.learner for e in groups["test"]})
    comparisons = []
    for seed in seeds:
        generated = generator.generate(test_count, seed)
        measured = distances(groups["test"], generated)
        checks = {name: measured[name] <= thresholds[name] for name in thresholds}
        comparisons.append(
            {
                "seed": seed,
                "generated_events": len(generated),
                "distances": measured,
                "checks": checks,
                "passes_all": all(checks.values()),
            }
        )
    return {
        "status": "exploratory observational fidelity checks; not validated for counterfactuals",
        "generator": generator_name,
        "threshold_definition": "max(explicit floor, 2 * real train-vs-development distance)",
        "real_train_vs_development": real_reference,
        "fixed_thresholds": thresholds,
        "real_train_vs_test": distances(groups["test"], groups["train"]),
        "synthetic_vs_test": comparisons,
        "limitations": [
            "Generator outputs unordered bags; no chronology, acquisition or intervention effects are validated.",
            "Threshold multiplier and floors are research sensitivity settings, not expert-approved criteria.",
            (
                "The underlying dataset and earlier pilot test results w"
                "ere already inspected; this is not preregistration."
            ),
            "A passing score does not imply simulator validity, fairness, or accurate individual mastery.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--generator", choices=("independent", "structured"), default="independent")
    args = parser.parse_args()
    result = run(args.forget_se, generator_name=args.generator)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
