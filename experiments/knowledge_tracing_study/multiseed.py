"""Repeat isolated toy policy comparisons across independent scenario seeds."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from . import gate_benchmark, routing_benchmark


def run(seeds=(101, 102, 103), learners=100):
    seeds = tuple(seeds)
    if len(seeds) < 3 or len(set(seeds)) != len(seeds):
        raise ValueError("provide at least three distinct seeds")
    routes = [routing_benchmark.run(seed=s, learners=learners) for s in seeds]
    gates = [gate_benchmark.run(seed=s, learners=learners) for s in seeds]
    route_mean = defaultdict(list)
    gate_counts = defaultdict(lambda: {"proofs": 0, "false_proofs": 0, "true_proofs": 0, "truly_mastered": 0})
    for report in routes:
        for name, score in report["mean_assessment_accuracy"].items():
            route_mean[name].append(score)
    for report in gates:
        for name, counts in report["results"].items():
            for key in gate_counts[name]:
                gate_counts[name][key] += counts[key]
    for counts in gate_counts.values():
        counts["false_proof_fraction"] = counts["false_proofs"] / counts["proofs"] if counts["proofs"] else None
        counts["coverage"] = counts["true_proofs"] / counts["truly_mastered"] if counts["truly_mastered"] else None
    return {
        "seeds": seeds,
        "learners_per_seed": learners,
        "routing": {name: {"mean": mean(values), "by_seed": values} for name, values in route_mean.items()},
        "gates": dict(gate_counts),
        "limitations": [
            "exploratory rerun after pilot inspection, not prospective preregistration",
            "toy worlds are not validated against observed learners",
            "source cohorts and real-world mastery are not represented",
            "per-seed observations are correlated within the same world family; no generalization guarantee",
            "gates use a scenario-specific reference criterion and untuned illustrative thresholds",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[101, 102, 103])
    parser.add_argument("--learners", type=int, default=100)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.seeds, args.learners)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
