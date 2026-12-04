"""Two-skill cognitive-diagnosis toy stress test; not a validated mastery test."""

import argparse
import json
import random
from pathlib import Path

from . import worlds
from .dina import DINA
from .gate_benchmark import interval
from .gates import FixedRule, Item, Response


def run(seed=71, learners=200, steps=18):
    if learners < 1 or steps < 6:
        raise ValueError("need positive learners and at least six questions")
    rng = random.Random(seed)
    q_matrix = {f"q{i}": ((1, 0), (0, 1), (1, 1))[i % 3] for i in range(steps)}
    slip = dict.fromkeys(q_matrix, 0.1)
    guess = dict.fromkeys(q_matrix, 0.25)
    result = {
        name: {"proofs": 0, "false_proofs": 0, "truly_mastered": 0, "true_proofs": 0}
        for name in ("dina", "fixed_4_of_5")
    }
    for n in range(learners):
        family = ("continuous", "competency", "memorizer", "no_learning")[n % 4]
        world = worlds.World(family, seed, str(n), {"a": rng.random(), "b": rng.random()}, forgetting_rate=0)
        references = []
        for skill in ("a", "b"):
            ref = worlds.Item(f"ref-{skill}", skill, "ref", 0.5)
            _, truth = world.probe(worlds.Action(ref, 0, f"ref-{skill}", practice=False))
            references.append(truth.success_probability >= 0.6)
        mastered = all(references)
        gates = {
            "dina": DINA("v1", ("a", "b"), q_matrix, slip, guess, (1, 1, 1, 1), 0.95),
            "fixed_4_of_5": FixedRule("v1", ("a", "b"), 4, 5),
        }
        for name in gates:
            result[name]["truly_mastered"] += mastered
        decided = set()
        for i in range(steps):
            item_id = f"q{i}"
            requirement = q_matrix[item_id]
            target = "a" if requirement == (1, 0) else "b"
            prerequisite = "a" if requirement == (1, 1) else None
            family_id = "a" if i % 2 == 0 else "b"
            item = worlds.Item(item_id, target, family_id, 0.5, prerequisite)
            event, _ = world.step(worlds.Action(item, 0, f"check-{i}", practice=False))
            evidence = Response(
                f"e{i}",
                Item(item_id, family_id, "v1", 0, guess=0.25),
                event.first_correct,
                True,
                True,
                True,
                True,
                True,
            )
            for name, gate in gates.items():
                if name in decided:
                    continue
                gate.update(evidence)
                if gate.decision() == "PROVEN":
                    decided.add(name)
                    result[name]["proofs"] += 1
                    result[name]["false_proofs"] += not mastered
                    result[name]["true_proofs"] += mastered
    for metrics in result.values():
        metrics["false_proof_fraction"] = metrics["false_proofs"] / metrics["proofs"] if metrics["proofs"] else None
        metrics["coverage"] = metrics["true_proofs"] / metrics["truly_mastered"] if metrics["truly_mastered"] else None
        metrics["nonmastered"] = learners - metrics["truly_mastered"]
        metrics["false_positive_rate"] = (
            metrics["false_proofs"] / metrics["nonmastered"] if metrics["nonmastered"] else None
        )
        metrics["false_proof_wilson_95"] = interval(metrics["false_proofs"], metrics["proofs"])
        metrics["coverage_wilson_95"] = interval(metrics["true_proofs"], metrics["truly_mastered"])
    return {
        "seed": seed,
        "learners": learners,
        "steps": steps,
        "results": result,
        "reference": "both skill-specific fresh-item simulated success probabilities >= .6",
        "limitations": [
            "synthetic criterion and world are uncalibrated",
            "DINA slip, guess and threshold are illustrative, not fitted",
            "different world families need not satisfy DINA local independence",
            "one fixed path and no policy or real-world mastery claim",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=71)
    parser.add_argument("--learners", type=int, default=200)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.seed, args.learners)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
