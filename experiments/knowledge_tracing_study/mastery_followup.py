"""Exploratory proof-gate screen on paired synthetic learners.

The plan specifies M00–M17 with a different mapping; method names below are
not aliases for those plan IDs and do not establish full plan coverage. Existing gate
implementations, not claims of 18 newly invented or validated methods. All
settings are illustrative and frozen before this run. No result establishes
real-world mastery, learning, or a fleet-level false-discovery guarantee.
"""

import argparse
import json
import math
import random
from pathlib import Path

from . import proof_matrix, worlds
from .gates import Item
from .gates_decision import BayesianDecisionRisk

# These named controls are not the plan's M00–M17 mapping.
METHODS = (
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
    "dina",
    "decision_risk",
)
MAPPING = {name: name for name in METHODS}


def make_candidates(steps):
    if type(steps) is not int or steps < 4:
        raise ValueError("steps must be an integer of at least four")
    gates = proof_matrix.make_gates(steps)
    bank = tuple(Item(f"q{i}", "a" if i % 4 in (0, 3) else "b", "v1", 0, guess=0.25) for i in range(steps))
    grid = tuple(i / 5 for i in range(-20, 21))
    weights = tuple(math.exp(-x * x / 2) for x in grid)
    gates["decision_risk"] = BayesianDecisionRisk("v1", bank, grid, weights, 1, 20, 1, 0.01, 0.5)
    return {identifier: gates[name] for identifier, name in MAPPING.items()}


def run(seeds=(4101, 4102, 4103), learners=100, steps=24):
    seeds = tuple(seeds)
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int for s in seeds):
        raise ValueError("seeds must be distinct integers")
    if type(learners) is not int or learners < 1 or type(steps) is not int or steps < 4:
        raise ValueError("need positive learners and at least four checks")
    pooled = {family: {name: proof_matrix._row() for name in MAPPING} for family in proof_matrix.WORLD_FAMILIES}
    by_seed = {}
    for seed in seeds:
        by_seed[str(seed)] = {}
        for family in proof_matrix.WORLD_FAMILIES:
            rows = {name: proof_matrix._row() for name in MAPPING}
            rng = random.Random(f"{seed}:{family}")
            for index in range(learners):
                world = worlds.World(
                    family, seed, f"{family}-{index}", {"a": rng.random(), "b": rng.random()}, forgetting_rate=0
                )
                mastered = all(
                    world.probe(
                        worlds.Action(worlds.Item(f"ref-{skill}", skill, "ref", 0.5), 0, f"ref-{skill}", practice=False)
                    )[1].success_probability
                    >= 0.6
                    for skill in ("a", "b")
                )
                models = make_candidates(steps)
                for row in rows.values():
                    row["learners"] += 1
                    row["mastered"] += mastered
                    row["nonmastered"] += not mastered
                stopped = set()
                for i in range(steps):
                    requirement = ((1, 0), (0, 1), (1, 1))[i % 3]
                    target = "a" if requirement == (1, 0) else "b"
                    family_label = "a" if i % 4 in (0, 3) else "b"
                    item_id = f"q{i}"
                    item = worlds.Item(item_id, target, family_label, 0.5, "a" if requirement == (1, 1) else None)
                    obs, _ = world.step(
                        worlds.Action(item, 0, f"check-{i}", feedback=False, help=False, practice=False)
                    )
                    event = proof_matrix.proof_event(obs, item_id, family_label, i)
                    for name, gate in models.items():
                        if name in stopped:
                            continue
                        # The finite-bank rule may reject or defer before seeing an item.
                        if gate.decision() != "PROVISIONAL":
                            stopped.add(name)
                            continue
                        if not gate.update(event):
                            raise RuntimeError(f"{name} rejected protocol evidence")
                        decision = gate.decision()
                        if decision == "PROVEN":
                            row = rows[name]
                            row["proofs"] += 1
                            row["true_proofs"] += mastered
                            row["false_proofs"] += not mastered
                            row["checks_to_proof"] += i + 1
                        if decision != "PROVISIONAL":
                            stopped.add(name)
            for name, row in rows.items():
                for key, value in row.items():
                    pooled[family][name][key] += value
            by_seed[str(seed)][family] = {name: proof_matrix._metrics(row) for name, row in rows.items()}
    return {
        "mapping_status": "named experimental controls; not the plan M00–M17 mapping",
        "candidates": MAPPING,
        "seeds": list(seeds),
        "learners_per_world_per_seed": learners,
        "max_checks": steps,
        "reference": "both simulated skill-specific reference success probabilities >= 0.60",
        "by_seed_and_world": by_seed,
        "by_world": {
            family: {name: proof_matrix._metrics(row) for name, row in rows.items()} for family, rows in pooled.items()
        },
        "limitations": [
            "Uncalibrated synthetic worlds and illustrative reference, not real mastery or learning.",
            "Fixed illustrative parameters; no development-set tuning or held-out real data.",
            "Fixed paired path, no feedback, learning, adaptive selection or forgetting during checks.",
            "Models have different estimands and assumptions; reference is not any model null.",
            "Wilson intervals are descriptive and do not adjust for seed heterogeneity or model misspecification.",
            "Repeated inspection of fixed-sample Wilson bounds is not anytime-valid.",
            (
                "E-process error control requires its stated conditional null and "
                "one episode; it does not guarantee false-proof fraction."
            ),
            "Decision-risk method can reject or defer before all checks; unresolved gates remain provisional.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=(4101, 4102, 4103))
    parser.add_argument("--learners", type=int, default=100)
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.seeds, args.learners, args.steps), indent=2) + "\n")


if __name__ == "__main__":
    main()
