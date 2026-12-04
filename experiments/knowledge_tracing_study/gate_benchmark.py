"""Paired fixed-question mastery-gate stress test, not a production proof evaluation."""

import argparse
import json
import math
import random
from pathlib import Path

from . import gates, gates_extra, gates_more, worlds


def interval(successes, total):
    """Wilson 95% interval; null when no cases are available."""
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    den = 1 + z * z / total
    center = (p + z * z / (2 * total)) / den
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [0.0 if successes == 0 else max(0.0, center - half), 1.0 if successes == total else min(1.0, center + half)]


def run(seed=2026, learners=300, steps=24):
    if learners < 1 or steps < 2:
        raise ValueError("need positive learners and at least two steps")
    results = {
        name: {"proofs": 0, "false_proofs": 0, "truly_mastered": 0, "true_proofs": 0, "questions_to_proof": 0}
        for name in (
            "fixed_4_of_5",
            "streak_4",
            "grid",
            "elo",
            "guess_aware_elo",
            "sprt",
            "mixture_e",
            "beta_binomial",
            "wilson",
            "hoeffding",
            "bernoulli_e",
            "two_state",
            "glr",
            "uncertain_grid",
            "parallel_elo",
            "conservative_elo",
        )
    }
    grid = [i / 5 for i in range(-20, 21)]
    weights = [math.exp(-x * x / 2) for x in grid]
    rng = random.Random(seed)
    stratified = {}
    for idx in range(learners):
        strength = rng.random()
        family = ("continuous", "competency", "memorizer", "no_learning")[idx % 4]
        world = worlds.World(family, seed, f"learner-{idx}", {"s": strength}, forgetting_rate=0)
        # A fresh medium reference probe estimates a scenario-specific criterion,
        # which is not a real mastery label and is intentionally not passed to gates.
        ref = worlds.Item("reference", "s", "reference", 0.5)
        _, truth = world.probe(worlds.Action(ref, 0, "reference", practice=False))
        mastered = truth.success_probability >= 0.60
        factories = {
            "fixed_4_of_5": lambda: gates.FixedRule("v1", ("a", "b"), 4, 5),
            "streak_4": lambda: gates.FixedRule("v1", ("a", "b"), 4, 4, streak=True),
            "grid": lambda: gates.GridIRT("v1", ("a", "b"), grid, weights, 1.0, 0.95),
            "elo": lambda: gates.Elo("v1", ("a", "b"), 0, 1, 1.0),
            "guess_aware_elo": lambda: gates.Elo("v1", ("a", "b"), 0, 1, 1.0, True),
            "sprt": lambda: gates.SPRT("v1", ("a", "b"), 0.5, 1.5, math.log(20)),
            "mixture_e": lambda: gates.MixtureEProcess("v1", ("a", "b"), 0.5, (1.0, 1.5, 2.0), (1, 1, 1), 0.05),
            "beta_binomial": lambda: gates_extra.BetaBinomial("v1", ("a", "b"), 1, 1, 0.6, 0.95),
            "wilson": lambda: gates_extra.WilsonLowerBound("v1", ("a", "b"), 0.6, 0.05),
            "hoeffding": lambda: gates_extra.HoeffdingConfidenceSequence("v1", ("a", "b"), 0.6, 0.05),
            "bernoulli_e": lambda: gates_extra.BernoulliMixtureE(
                "v1", ("a", "b"), 0.6, (0.7, 0.8, 0.9), (1, 1, 1), 0.05
            ),
            "two_state": lambda: gates_extra.TwoStateBayes("v1", ("a", "b"), 0.5, 0.25, 0.1, 0.95),
            "glr": lambda: gates_more.SequentialGLR("v1", ("a", "b"), 0.5, (-2, -1, 0, 0.5), (1, 2, 3), math.log(20)),
            "uncertain_grid": lambda: gates_more.DifficultyUncertainGridIRT(
                "v1",
                ("a", "b"),
                grid,
                weights,
                {f"q{i}": ((-0.5, 1), (0, 2), (0.5, 1)) for i in range(steps)},
                1.0,
                0.95,
            ),
            "parallel_elo": lambda: gates_more.ParallelElo("v1", ("a", "b"), 0, 1, 1.0, True),
            "conservative_elo": lambda: gates_more.ConservativeElo("v1", ("a", "b"), 0, 1, 0.5, 1.0, 1.96, True),
        }
        models = {name: factory() for name, factory in factories.items()}
        for name in results:
            results[name]["truly_mastered"] += mastered
            key = (family, name)
            if key not in stratified:
                stratified[key] = {
                    "learners": 0,
                    "proofs": 0,
                    "false_proofs": 0,
                    "nonmastered": 0,
                    "mastered": 0,
                    "true_proofs": 0,
                }
            stratified[key]["learners"] += 1
            stratified[key]["nonmastered"] += not mastered
            stratified[key]["mastered"] += mastered
        proven = set()
        for step in range(steps):
            # Both deterministic parallel-Elo chains receive both families.
            label = "a" if step % 4 in (0, 3) else "b"
            item_id = f"q{step}"
            item = worlds.Item(item_id, "s", label, 0.5)
            observation, _ = world.step(worlds.Action(item, 0, f"check-{step}", practice=False))
            # Gate model parameters are neutral assumptions, not simulator truth.
            evidence = gates.Response(
                f"e{step}",
                gates.Item(item_id, label, "v1", 0.0, guess=0.25),
                observation.first_correct,
                True,
                True,
                True,
                True,
                True,
            )
            for name, gate in models.items():
                if name in proven:
                    continue
                gate.update(evidence)
                if gate.decision() == "PROVEN":
                    proven.add(name)
                    result = results[name]
                    result["proofs"] += 1
                    result["false_proofs"] += not mastered
                    result["true_proofs"] += mastered
                    result["questions_to_proof"] += step + 1
                    row = stratified[(family, name)]
                    row["proofs"] += 1
                    row["false_proofs"] += not mastered
                    row["true_proofs"] += mastered
    for result in results.values():
        result["false_proof_fraction"] = result["false_proofs"] / result["proofs"] if result["proofs"] else None
        result["coverage"] = result["true_proofs"] / result["truly_mastered"] if result["truly_mastered"] else None
        result["mean_checks"] = result["questions_to_proof"] / result["proofs"] if result["proofs"] else None
        result["nonmastered"] = learners - result["truly_mastered"]
        result["nonmaster_false_positive_rate"] = (
            result["false_proofs"] / result["nonmastered"] if result["nonmastered"] else None
        )
        result["false_proof_fraction_wilson_95"] = interval(result["false_proofs"], result["proofs"])
        result["nonmaster_false_positive_wilson_95"] = interval(result["false_proofs"], result["nonmastered"])
        result["true_coverage_wilson_95"] = interval(result["true_proofs"], result["truly_mastered"])
    return {
        "seed": seed,
        "learners": learners,
        "max_checks": steps,
        "reference_probability_cutoff": 0.60,
        "results": results,
        "by_world_family": {
            family: {name: value for (f, name), value in stratified.items() if f == family}
            for family in sorted({f for f, _ in stratified})
        },
        "limitations": [
            "uncalibrated toy environments; not empirical mastery or Funda proof",
            "parameters illustrative, no tuning or independent held-out confirmation",
            "single reference-item criterion may have no truly mastered cases",
            "common fixed sequence; not a matched-time adaptive policy trial",
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--learners", type=int, default=300)
    p.add_argument("--steps", type=int, default=24)
    p.add_argument("--output", required=True)
    args = p.parse_args()
    result = run(args.seed, args.learners, args.steps)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
