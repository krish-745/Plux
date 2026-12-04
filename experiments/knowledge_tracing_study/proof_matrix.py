"""Paired, held-out synthetic proof-gate comparisons; not evidence of learning.

All thresholds are fixed illustrative settings from gate_benchmark before running
these seeds. The same fresh independent responses go to every comparator.
"""

import argparse
import json
import math
import random
from pathlib import Path

from . import gates, gates_extra, gates_more, worlds
from .dina import DINA
from .gate_benchmark import interval

WORLD_FAMILIES = ("continuous", "competency", "memorizer", "no_learning")
HELD_OUT_SEEDS = (4101, 4102, 4103)


def make_gates(steps):
    """Fixed illustrative configurations, shared across every world and seed."""
    grid = [i / 5 for i in range(-20, 21)]
    weights = [math.exp(-x * x / 2) for x in grid]
    bank = ("a", "b")
    q = {f"q{i}": ((1, 0), (0, 1), (1, 1))[i % 3] for i in range(steps)}
    return {
        "fixed_4_of_5": gates.FixedRule("v1", bank, 4, 5),
        "streak_4": gates.FixedRule("v1", bank, 4, 4, streak=True),
        "grid": gates.GridIRT("v1", bank, grid, weights, 1, 0.95),
        "elo": gates.Elo("v1", bank, 0, 1, 1),
        "guess_aware_elo": gates.Elo("v1", bank, 0, 1, 1, True),
        "sprt": gates.SPRT("v1", bank, 0.5, 1.5, math.log(20)),
        "mixture_e": gates.MixtureEProcess("v1", bank, 0.5, (1, 1.5, 2), (1, 1, 1), 0.05),
        "beta_binomial": gates_extra.BetaBinomial("v1", bank, 1, 1, 0.6, 0.95),
        "wilson": gates_extra.WilsonLowerBound("v1", bank, 0.6, 0.05),
        "hoeffding": gates_extra.HoeffdingConfidenceSequence("v1", bank, 0.6, 0.05),
        "bernoulli_e": gates_extra.BernoulliMixtureE("v1", bank, 0.6, (0.7, 0.8, 0.9), (1, 1, 1), 0.05),
        "two_state": gates_extra.TwoStateBayes("v1", bank, 0.5, 0.25, 0.1, 0.95),
        "glr": gates_more.SequentialGLR("v1", bank, 0.5, (-2, -1, 0, 0.5), (1, 2, 3), math.log(20)),
        "uncertain_grid": gates_more.DifficultyUncertainGridIRT(
            "v1", bank, grid, weights, {k: ((-0.5, 1), (0, 2), (0.5, 1)) for k in q}, 1, 0.95
        ),
        "parallel_elo": gates_more.ParallelElo("v1", bank, 0, 1, 1, True),
        "conservative_elo": gates_more.ConservativeElo("v1", bank, 0, 1, 0.5, 1, 1.96, True),
        "dina": DINA("v1", bank, q, dict.fromkeys(q, 0.1), dict.fromkeys(q, 0.25), (1, 1, 1, 1), 0.95),
    }


def proof_event(observation, item_id, family, step, episode=""):
    """Build evidence only from the known independent, no-help protocol."""
    if (
        observation.item != item_id
        or observation.family != family
        or observation.opportunity != f"check-{step}"
        or observation.help_requested
        or observation.assisted_correct is not None
        or type(observation.first_correct) is not bool
    ):
        raise ValueError("observation does not match independent proof protocol")
    return gates.Response(
        f"{episode}:e{step}" if episode else f"e{step}",
        gates.Item(item_id, family, "v1", 0, guess=0.25),
        observation.first_correct,
        True,
        True,
        True,
        True,
        True,
    )


def _row():
    return dict(learners=0, mastered=0, nonmastered=0, proofs=0, true_proofs=0, false_proofs=0, checks_to_proof=0)


def _metrics(row):
    row = row.copy()
    for name, numerator, denominator in (
        ("precision", "true_proofs", "proofs"),
        ("false_proof_fraction", "false_proofs", "proofs"),
        ("coverage", "true_proofs", "mastered"),
        ("false_positive_rate", "false_proofs", "nonmastered"),
    ):
        n, d = row[numerator], row[denominator]
        row[name] = n / d if d else None
        row[name + "_wilson_95"] = interval(n, d)
    row["mean_checks_to_proof"] = row["checks_to_proof"] / row["proofs"] if row["proofs"] else None
    return row


def run(seeds=HELD_OUT_SEEDS, learners=100, steps=24, gate_factory=make_gates, unique_episode_ids=False):
    seeds = tuple(seeds)
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int for s in seeds):
        raise ValueError("seeds must be distinct integers")
    if type(learners) is not int or learners < 1 or type(steps) is not int or steps < 2:
        raise ValueError("need positive learners per world and at least two checks")
    names = tuple(gate_factory(steps))
    pooled = {world: {name: _row() for name in names} for world in WORLD_FAMILIES}
    by_seed = {}
    for seed in seeds:
        per_world = {}
        for family in WORLD_FAMILIES:
            rows = {name: _row() for name in names}
            rng = random.Random(f"{seed}:{family}")
            for index in range(learners):
                world = worlds.World(
                    family, seed, f"{family}-{index}", {"a": rng.random(), "b": rng.random()}, forgetting_rate=0
                )
                # Evaluator-only fresh probes; never exposed to a gate.
                mastered = all(
                    world.probe(
                        worlds.Action(worlds.Item(f"ref-{skill}", skill, "ref", 0.5), 0, f"ref-{skill}", practice=False)
                    )[1].success_probability
                    >= 0.6
                    for skill in ("a", "b")
                )
                models = gate_factory(steps)
                for row in rows.values():
                    row["learners"] += 1
                    row["mastered"] += mastered
                    row["nonmastered"] += not mastered
                decided = set()
                for i in range(steps):
                    item_id = f"q{i}"
                    requirement = ((1, 0), (0, 1), (1, 1))[i % 3]
                    target = "a" if requirement == (1, 0) else "b"
                    label = "a" if i % 4 in (0, 3) else "b"
                    item = worlds.Item(item_id, target, label, 0.5, "a" if requirement == (1, 1) else None)
                    observation, _ = world.step(
                        worlds.Action(item, 0, f"check-{i}", feedback=False, help=False, practice=False)
                    )
                    episode = f"{seed}:{family}:{index}" if unique_episode_ids else ""
                    event = proof_event(observation, item_id, label, i, episode)
                    for name, gate in models.items():
                        if name in decided:
                            continue
                        if not gate.update(event):
                            raise RuntimeError(f"{name} rejected protocol evidence")
                        if gate.decision() == "PROVEN":
                            decided.add(name)
                            row = rows[name]
                            row["proofs"] += 1
                            row["true_proofs"] += mastered
                            row["false_proofs"] += not mastered
                            row["checks_to_proof"] += i + 1
            for name in names:
                for key, value in rows[name].items():
                    pooled[family][name][key] += value
            per_world[family] = {name: _metrics(row) for name, row in rows.items()}
        by_seed[str(seed)] = per_world
    return {
        "seeds": list(seeds),
        "learners_per_world_per_seed": learners,
        "max_checks": steps,
        "reference": "both fresh skill-specific medium-item simulated success probabilities >= 0.60",
        "by_seed_and_world": by_seed,
        "by_world": {family: {name: _metrics(row) for name, row in rows.items()} for family, rows in pooled.items()},
        "limitations": [
            "Uncalibrated synthetic worlds and reference criterion; no real-world mastery or learning claim.",
            "Fixed illustrative gate parameters, not tuned or calibrated; held-out seeds are simulation draws only.",
            (
                "All gates receive the same fixed item sequence; DINA as"
                "sumes a two-skill Q-matrix while other gates use a unid"
                "imensional or pooled model."
            ),
            "Worlds may have no reference-positive cases; undefined rates and intervals are null.",
            (
                "Wilson intervals describe binomial sampling uncertainty"
                " only; pooled intervals do not account for seed heterog"
                "eneity or model misspecification."
            ),
            (
                "No practice, feedback, assistance, adaptive selection o"
                "r forgetting during checks; this is not a deployment ev"
                "aluation."
            ),
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=HELD_OUT_SEEDS)
    parser.add_argument("--learners", type=int, default=100, help="learners per world per seed")
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(run(args.seeds, args.learners, args.steps), indent=2) + "\n")


if __name__ == "__main__":
    main()
