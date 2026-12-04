"""Development-fitted routing and shadow-belief comparison in toy worlds.

Simulated response data are not validated learning or mastery; budget is a
count of actions, not observed student minutes. Fit and test seeds are disjoint.
"""

import argparse
import itertools
import json
import random
from pathlib import Path
from statistics import mean

from . import worlds
from .hybrid import blend, fit_blend
from .predictors import Counts
from .predictors_extra import DiagnosticIRT
from .review_followup import interval
from .routing_benchmark import fit_development, item_bank

POLICIES = ("fixed", "pfa", "lkt", "grid_target", "grid_information", "gated_lkt_grid", "blend_lkt_grid")
FAMILIES = ("continuous", "competency", "memorizer", "no_learning")
MEMORIES = ("power", "mixture")
MECHANISMS = ("fixed_gain", "difficulty_sensitive")


class RoutingWorld(worlds.World):
    """Ablate whether practice gain depends on demand relative to hidden skill.

    This independent evaluator mechanism is illustrative, not data calibrated.
    The routing policy does not receive the latent skill value or gain.
    """

    def __init__(self, *args, mechanism="fixed_gain", **kwargs):
        super().__init__(*args, **kwargs)
        if mechanism not in MECHANISMS:
            raise ValueError("unknown learning mechanism")
        self.mechanism = mechanism

    def step(self, action):
        original_rate = self.learning_rate
        if self.mechanism == "difficulty_sensitive" and action.practice:
            skill = self._skills[action.item.skill].strength
            match = max(0.0, 1.0 - abs(skill - action.item.difficulty))
            self.learning_rate *= 0.25 + 0.75 * match
        try:
            return super().step(action)
        finally:
            self.learning_rate = original_rate


def variance(grid):
    mu = float(grid.points @ grid.mass)
    return float(((grid.points - mu) ** 2) @ grid.mass)


def collect_development(pfa, lkt, seed=81235, learners=80, steps=16):
    """Fixed shuffled items; all predictions occur before the current answer."""
    bank = item_bank(seed + 100)
    rows = []
    for learner in range(learners):
        rng = random.Random(seed * 1000 + learner)
        family = FAMILIES[learner % len(FAMILIES)]
        memory = MEMORIES[(learner // len(FAMILIES)) % len(MEMORIES)]
        world = worlds.World(family, seed, f"dev-{learner}", {"skill": rng.random()}, memory=memory)
        history = list(bank)
        rng.shuffle(history)
        a, b, grid = Counts(pfa), Counts(lkt, True), DiagnosticIRT()
        for index, (item, difficulty) in enumerate(history[:steps]):
            x, y, var = b.predict(difficulty), grid.predict(difficulty), variance(grid)
            observation, _ = world.step(worlds.Action(item, index, f"slot-{index}"))
            answer = int(observation.first_correct)
            rows.append((x, y, var, answer))
            a.observe(answer)
            b.observe(answer)
            grid.observe(answer, difficulty)
    return rows


def choose_rules(rows):
    if not rows:
        raise ValueError("development observations required")
    weight = fit_blend([(a, b, outcome) for a, b, _, outcome in rows])
    candidates = (0.2, 0.4, 0.6, 0.8, 1.1)
    scores = {
        str(threshold): mean(((b if var <= threshold else a) - y) ** 2 for a, b, var, y in rows)
        for threshold in candidates
    }
    threshold = min(candidates, key=lambda x: (scores[str(x)], x))
    return {
        "blend_weight_lkt": weight,
        "variance_threshold": threshold,
        "development_brier_by_threshold": scores,
        "development_events": len(rows),
    }


def run_arm(policy, seed, learner, family, memory, pfa, lkt, rules, steps=16, mechanism="fixed_gain"):
    if policy not in POLICIES or not 1 <= steps <= 36:
        raise ValueError("invalid policy or steps")
    rng = random.Random(seed * 1000 + learner)
    world = RoutingWorld(family, seed, f"test-{learner}", {"skill": rng.random()}, memory=memory, mechanism=mechanism)
    bank = list(item_bank(seed + 200))
    a, b, grid = Counts(pfa), Counts(lkt, True), DiagnosticIRT()
    predictions, chosen, switched = [], [], 0
    for index in range(steps):

        def score(pair):
            item, difficulty = pair
            if policy == "fixed":
                return (0.0, item.id)
            if policy == "grid_information":
                return (-grid.information_gain(difficulty), item.id)
            if policy == "pfa":
                p = a.predict(difficulty)
            elif policy == "lkt":
                p = b.predict(difficulty)
            elif policy == "grid_target":
                p = grid.predict(difficulty)
            elif policy == "gated_lkt_grid":
                p = grid.predict(difficulty) if variance(grid) <= rules["variance_threshold"] else b.predict(difficulty)
            else:
                p = blend(b.predict(difficulty), grid.predict(difficulty), rules["blend_weight_lkt"])
            return (abs(p - 0.7), item.id)

        choice = min(range(len(bank)), key=lambda j: score(bank[j]))
        item, difficulty = bank.pop(choice)
        switched += int(policy == "gated_lkt_grid" and variance(grid) <= rules["variance_threshold"])
        pre = {"pfa": a.predict(difficulty), "lkt": b.predict(difficulty), "grid": grid.predict(difficulty)}
        obs, _ = world.step(worlds.Action(item, index, f"slot-{index}"))
        answer = int(obs.first_correct)
        predictions.append({name: (prediction - answer) ** 2 for name, prediction in pre.items()})
        chosen.append(item.id)
        a.observe(answer)
        b.observe(answer)
        grid.observe(answer, difficulty)
    probes = []
    for index in range(6):
        item = worlds.Item(f"transfer-{index}", "skill", f"transfer-family-{index % 2}", 0.5)
        obs, truth = world.probe(worlds.Action(item, steps + 7, item.id, practice=False))
        probes.append((int(obs.first_correct), truth.success_probability))
    return {
        "policy": policy,
        "seed": seed,
        "learner": learner,
        "family": family,
        "memory": memory,
        "mechanism": mechanism,
        "practice_actions": steps,
        "fresh_accuracy": mean(a for a, _ in probes),
        "fresh_expected_accuracy": mean(b for _, b in probes),
        "shadow_brier": {name: mean(row[name] for row in predictions) for name in ("pfa", "lkt", "grid")},
        "item_diversity": len(set(chosen)),
        "gated_grid_actions": switched,
        "posterior_variance": variance(grid),
    }


def benchmark(seeds=(9101, 9102, 9103), learners=20, steps=16):
    if not seeds or len(set(seeds)) != len(seeds) or 81234 in seeds or 81235 in seeds or learners < 2:
        raise ValueError("test seeds must be unique and disjoint from training and development")
    pfa, lkt = fit_development(81234)
    rules = choose_rules(collect_development(pfa, lkt))
    runs = [
        run_arm(policy, seed, learner, family, memory, pfa, lkt, rules, steps, mechanism)
        for family, memory, mechanism, seed, learner, policy in itertools.product(
            FAMILIES, MEMORIES, MECHANISMS, seeds, range(learners), POLICIES
        )
    ]
    summary = []
    for family, memory, mechanism in itertools.product(FAMILIES, MEMORIES, MECHANISMS):
        subgroup = [r for r in runs if (r["family"], r["memory"], r["mechanism"]) == (family, memory, mechanism)]
        base = {(r["seed"], r["learner"]): r for r in subgroup if r["policy"] == "fixed"}
        for policy in POLICIES:
            group = [r for r in subgroup if r["policy"] == policy]
            by_seed = [
                mean(
                    r["fresh_accuracy"] - base[(r["seed"], r["learner"])]["fresh_accuracy"]
                    for r in group
                    if r["seed"] == seed
                )
                for seed in seeds
            ]
            summary.append(
                {
                    "family": family,
                    "memory": memory,
                    "mechanism": mechanism,
                    "policy": policy,
                    "learners": len(group),
                    "fresh_accuracy": mean(r["fresh_accuracy"] for r in group),
                    "fresh_expected_accuracy": mean(r["fresh_expected_accuracy"] for r in group),
                    "paired_fresh_difference_vs_fixed_by_seed": by_seed,
                    "paired_difference_seed_bootstrap_95": interval(by_seed)["ci95"] if len(seeds) > 1 else None,
                    "mean_gated_grid_actions": mean(r["gated_grid_actions"] for r in group),
                    "mean_posterior_variance": mean(r["posterior_variance"] for r in group),
                    "shadow_brier": {k: mean(r["shadow_brier"][k] for r in group) for k in ("pfa", "lkt", "grid")},
                }
            )
    return {
        "status": "toy matched-action routing; not evidence of real learning",
        "train_seed": 81234,
        "development_seed": 81235,
        "test_seeds": list(seeds),
        "learners_per_seed_world": learners,
        "practice_actions": steps,
        "rules": rules,
        "summary": summary,
        "runs": runs,
        "limitations": [
            worlds.LIMITATIONS,
            "Variance gate is tuned for prediction, not a calibrated readiness rule.",
            "Item difficulties are illustrative authored labels, not verified calibrated evidence.",
            "Available budget is number of actions, not matched real student minutes; no proof or review.",
            "Test seeds differ but same world families; confidence intervals use only seed means.",
            "Different actions lead to different practice histories; no real intervention outcomes are observed.",
            "In fixed-gain worlds, learning ignores question difficulty and routing cannot improve latent learning. "
            "The separate difficulty-sensitive world assumes an unvalidated demand-to-skill gain function.",
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    p.add_argument("--learners", type=int, default=20)
    args = p.parse_args()
    Path(args.output).write_text(json.dumps(benchmark(learners=args.learners), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
