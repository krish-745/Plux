"""Fixed-bank Bayesian stopping and curtailment synthetic sensitivity study."""

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

from .gates import Item, Response
from .gates_decision import BayesianDecisionRisk, ConfidenceBoundCurtailment
from .worlds import Action, World
from .worlds import Item as WorldItem


def run(seeds=(101, 102, 103), learners_per_world=100, steps=18):
    if not seeds or len(set(seeds)) != len(seeds) or learners_per_world < 1 or steps < 4:
        raise ValueError("invalid simulation dimensions")
    grid = tuple(i / 2 for i in range(-8, 9))
    weights = tuple(math.exp(-theta * theta / 2) for theta in grid)
    bank = tuple(Item(f"q{i}", "a" if i % 2 else "b", "v1", 0, guess=0.25) for i in range(steps))
    worlds = ("continuous", "competency", "memorizer", "no_learning")
    result = {}
    for family in worlds:
        summary = {name: Counter() for name in ("decision_risk", "curtailment")}
        for seed in seeds:
            rng = random.Random(f"{seed}:{family}")
            for n in range(learners_per_world):
                world = World(family, seed, f"{family}:{n}", {"s": rng.random()}, forgetting_rate=0)
                _, truth = world.probe(Action(WorldItem("ref", "s", "ref", 0.5), 0, "ref", practice=False))
                mastered = truth.success_probability >= 0.6
                models = {
                    "decision_risk": BayesianDecisionRisk("v1", bank, grid, weights, 0.5, 20, 1, 0.01, 0.5),
                    "curtailment": ConfidenceBoundCurtailment(
                        "v1", bank, grid, weights, 0.5, min(12, steps), 0.05, 0.95, 0.05
                    ),
                }
                for name in models:
                    summary[name]["learners"] += 1
                    summary[name]["mastered"] += mastered
                for i, item in enumerate(bank):
                    active = {name: gate for name, gate in models.items() if gate.decision() == "PROVISIONAL"}
                    if not active:
                        break
                    obs, _ = world.step(
                        Action(
                            WorldItem(item.id, "s", item.family, 0.5), 0, f"check-{i}", feedback=False, practice=False
                        )
                    )
                    response = Response(f"e{i}", item, obs.first_correct, True, True, True, True, True)
                    for gate in active.values():
                        if not gate.update(response):
                            raise RuntimeError("frozen-bank gate rejected valid evidence")
                for name, gate in models.items():
                    decision = gate.decision()
                    summary[name][decision.lower()] += 1
                    summary[name]["checks"] += len(gate.events)
                    if decision == "PROVEN":
                        summary[name]["true_proofs"] += mastered
                        summary[name]["false_proofs"] += not mastered
        result[family] = {}
        for name, counts in summary.items():
            for key in ("proven", "rejected", "deferred", "provisional", "true_proofs", "false_proofs"):
                counts[key] += 0
            result[family][name] = {
                **counts,
                "false_proof_fraction": counts["false_proofs"] / counts["proven"] if counts["proven"] else None,
                "coverage": counts["true_proofs"] / counts["mastered"] if counts["mastered"] else None,
                "mean_checks": counts["checks"] / counts["learners"],
            }
    return {
        "seeds": list(seeds),
        "learners_per_world_per_seed": learners_per_world,
        "steps": steps,
        "by_world": result,
        "limitations": [
            "Frozen-bank, same-path, uncalibrated toy observations; no real-world guarantees.",
            "Fixed decision costs and posterior parameters are illustrative, not independently tuned.",
            "Reference uses an arbitrary synthetic 0.6 success threshold and no practice during checks.",
            "Rejected and deferred decisions stop evidence collection; no adaptive intervention is measured.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--learners", type=int, default=100)
    args = parser.parse_args()
    result = run(learners_per_world=args.learners)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
