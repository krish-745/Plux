"""Five practice-routing arms: common fixed-log and closed-loop comparisons.

This research benchmark uses illustrative readiness thresholds and unvalidated
toy generators; observed logs cannot establish counterfactual routing effects.
"""

import argparse
import hashlib
import itertools
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from .. import worlds
from ..forget_se import load
from ..pfa_study.benchmark import rows_for
from ..pfa_study.model import fit as fit_pfa
from ..predictors import Counts, LaplaceIRT, fit_counts
from ..replay import sequences
from ..routing_benchmark import item_bank
from ..routing_next import RoutingWorld

ARMS = ("irt", "pfa", "lkt", "pfa_to_irt", "lkt_to_irt")
FAMILIES = ("continuous", "competency", "memorizer", "no_learning")
MEMORIES = ("power", "mixture")
MECHANISMS = ("fixed_gain", "difficulty_sensitive")
# None always stays with the starter; other choices require both prior clean
# calibrated evidence and concentration, not a question-count-only crossover.
RULES = (None, (2, 0.45), (2, 0.65), (4, 0.65), (4, 0.85), (6, 0.85))


def build_fits(rows):
    if not rows:
        raise ValueError("training rows required")
    pfa = fit_pfa(rows, specific=False, guess=0, penalty=0.01, tolerance=1e-5)
    if not pfa.converged:
        raise RuntimeError("PFA optimizer failed to converge")
    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["learner"], r["skill"])].append((r["difficulty"], 0.0, r["outcome"]))
    return pfa, fit_counts(list(grouped.values()), recent=True)


def new_states(lkt_coef):
    return {
        "irt": LaplaceIRT(0.55),
        "lkt": Counts(lkt_coef, recent=True),
        "successes": 0,
        "failures": 0,
        "clean_calibrated": 0,
    }


def pfa_predict(model, state, difficulty):
    return model.predict("skill", state["successes"], state["failures"], difficulty)


def prediction(arm, state, pfa, difficulty, rules, calibrated=True):
    irt = state["irt"].predict(difficulty, 0)
    pfa_p = pfa_predict(pfa, state, difficulty)
    lkt_p = state["lkt"].predict(difficulty, 0)
    if arm == "irt":
        return irt, False
    if arm in ("pfa", "lkt"):
        return (pfa_p if arm == "pfa" else lkt_p), False
    starter = "pfa" if arm == "pfa_to_irt" else "lkt"
    rule = rules[starter]
    ready = (
        rule is not None and calibrated and state["clean_calibrated"] >= rule[0] and state["irt"].variance <= rule[1]
    )
    return (irt if ready else (pfa_p if starter == "pfa" else lkt_p)), ready


def observe(state, y, difficulty, calibrated):
    state["irt"].observe(y, difficulty, 0)
    state["lkt"].observe(y)
    state["successes"] += y
    state["failures"] += 1 - y
    state["clean_calibrated"] += int(calibrated)


def trace_fixed(rows, pfa, lkt_coef):
    """Record paired pre-answer predictions and readiness features by learner-skill."""
    groups = defaultdict(list)
    for row in rows:
        groups[(row["learner"], row["skill"])].append(row)
    traces = []
    for (learner, _skill), history in sorted(groups.items()):
        state = new_states(lkt_coef)
        for row in history:
            d = row["difficulty"]
            traces.append(
                {
                    "learner": learner,
                    "outcome": row["outcome"],
                    "pfa": pfa_predict(pfa, state, d),
                    "lkt": state["lkt"].predict(d, 0),
                    "irt": state["irt"].predict(d, 0),
                    "variance": state["irt"].variance,
                    "clean_calibrated": state["clean_calibrated"],
                    "calibrated": row["item_seen_in_training"],
                }
            )
            observe(state, row["outcome"], d, row["item_seen_in_training"])
    return traces


def select_rules(traces):
    """Choose each starter's rule solely from the development fixed log."""
    if not traces:
        raise ValueError("development traces required")
    result, scores = {}, {}
    for starter in ("pfa", "lkt"):
        candidates = []
        for rule in RULES:
            preds = [
                r["irt"]
                if rule is not None
                and r["calibrated"]
                and r["clean_calibrated"] >= rule[0]
                and r["variance"] <= rule[1]
                else r[starter]
                for r in traces
            ]
            loss = mean((p - r["outcome"]) ** 2 for p, r in zip(preds, traces, strict=True))
            candidates.append((loss, rule))
        # Stable candidate ordering deliberately prefers never switching on ties.
        loss, rule = min(candidates, key=lambda x: x[0])
        result[starter] = rule
        scores[starter] = [{"rule": value, "brier": score} for score, value in candidates]
    return result, scores


def score_traces(traces, rules):
    groups = defaultdict(lambda: defaultdict(list))
    rows = {arm: [] for arm in ARMS}
    switch = defaultdict(int)
    for row in traces:
        for arm in ARMS:
            if arm == "irt":
                p, used = row["irt"], False
            elif arm in ("pfa", "lkt"):
                p, used = row[arm], False
            else:
                starter = "pfa" if arm == "pfa_to_irt" else "lkt"
                rule = rules[starter]
                used = bool(
                    rule is not None
                    and row["calibrated"]
                    and row["clean_calibrated"] >= rule[0]
                    and row["variance"] <= rule[1]
                )
                p = row["irt"] if used else row[starter]
            y = row["outcome"]
            rows[arm].append((p, y))
            groups[row["learner"]][arm].append((p - y) ** 2)
            switch[arm] += used
    names = sorted(groups)
    rng = random.Random(8301)
    boot = {a: [] for a in ARMS}
    for _ in range(1000):
        learners = rng.choices(names, k=len(names))
        for arm in ARMS:
            differences = [x - y for u in learners for x, y in zip(groups[u][arm], groups[u]["irt"], strict=True)]
            boot[arm].append(mean(differences))
    result = []
    for arm in ARMS:
        values = rows[arm]
        brier = mean((p - y) ** 2 for p, y in values)
        logloss = mean(-(y * np.log(max(p, 1e-12)) + (1 - y) * np.log(max(1 - p, 1e-12))) for p, y in values)
        interval = sorted(boot[arm])
        result.append(
            {
                "arm": arm,
                "events": len(values),
                "brier": brier,
                "log_loss": float(logloss),
                "irt_selected_events": switch[arm] if arm.endswith("_to_irt") else None,
                "paired_brier_difference_vs_irt_95": [interval[25], interval[974]],
            }
        )
    return {"test_learners": len(names), "test_events": len(traces), "arms": result}


def real_experiment(path):
    histories, exclusions = sequences(load(path))
    train = rows_for(histories, "train")
    dev = rows_for(histories, "development")
    test = rows_for(histories, "test")
    pfa, lkt = build_fits(train)
    development = trace_fixed(dev, pfa, lkt)
    rules, search = select_rules(development)
    return {
        "source_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "exclusions": exclusions,
        "train_learners": len({r["learner"] for r in train}),
        "development_learners": len({r["learner"] for r in dev}),
        "development_events": len(development),
        "rules": rules,
        "development_search": search,
        "test": score_traces(trace_fixed(test, pfa, lkt), rules),
        "limitations": [
            "Same observed questions for all arms: this measures prediction, "
            "not the effect of selecting different questions.",
            "Numeric order, first-answer and assistance semantics of FORGET-SE are unverified.",
            "Source skill identifiers may not correspond to Funda skills; "
            "calibration can use later cross-learner events.",
            "Item-seen status is only a calibration proxy, not evidence of statistically validated parameters.",
        ],
    }


def simulated_training(seed=81234, learners=120, steps=24):
    """Separate train worlds, learners, and item IDs from development and test."""
    rows = []
    bank = item_bank(seed + 100)
    for learner in range(learners):
        rng = random.Random(seed * 1000 + learner)
        world = worlds.World(
            FAMILIES[learner % 4],
            seed,
            f"train-{learner}",
            {"skill": rng.random()},
            memory=MEMORIES[(learner // 4) % 2],
        )
        items = list(bank)
        rng.shuffle(items)
        successes = failures = 0
        for i, (item, difficulty) in enumerate(items[:steps]):
            obs, _ = world.step(worlds.Action(item, i, f"slot-{i}"))
            rows.append(
                {
                    "learner": f"train-{learner}",
                    "skill": "skill",
                    "difficulty": difficulty,
                    "successes": successes,
                    "failures": failures,
                    "outcome": int(obs.first_correct),
                }
            )
            successes += int(obs.first_correct)
            failures += 1 - int(obs.first_correct)
    return rows


def simulation_trace(seed, learners, pfa, lkt, steps=24):
    bank = item_bank(seed + 100)
    rows = []
    for learner in range(learners):
        rng = random.Random(seed * 1000 + learner)
        world = worlds.World(
            FAMILIES[learner % 4], seed, f"dev-{learner}", {"skill": rng.random()}, memory=MEMORIES[(learner // 4) % 2]
        )
        items = list(bank)
        rng.shuffle(items)
        state = new_states(lkt)
        for i, (item, d) in enumerate(items[:steps]):
            p, _ = prediction("pfa", state, pfa, d, {}, True)
            lkt_prediction, _ = prediction("lkt", state, pfa, d, {}, True)
            q, _ = prediction("irt", state, pfa, d, {}, True)
            obs, _ = world.step(worlds.Action(item, i, f"slot-{i}"))
            rows.append(
                {
                    "learner": f"dev-{learner}",
                    "outcome": int(obs.first_correct),
                    "pfa": p,
                    "lkt": lkt_prediction,
                    "irt": q,
                    "variance": state["irt"].variance,
                    "clean_calibrated": state["clean_calibrated"],
                    "calibrated": True,
                }
            )
            observe(state, int(obs.first_correct), d, True)
    return rows


def simulate_arm(arm, seed, learner, family, memory, mechanism, pfa, lkt, rules, steps=24):
    rng = random.Random(seed * 1000 + learner)
    world = RoutingWorld(family, seed, f"test-{learner}", {"skill": rng.random()}, memory=memory, mechanism=mechanism)
    bank = list(item_bank(seed + 200))
    state = new_states(lkt)
    briers, switches, chosen = [], 0, []
    for index in range(steps):
        choice = min(
            range(len(bank)),
            key=lambda i: (abs(prediction(arm, state, pfa, bank[i][1], rules)[0] - 0.7), bank[i][0].id),
        )
        item, difficulty = bank.pop(choice)
        p, switched = prediction(arm, state, pfa, difficulty, rules)
        observation, _ = world.step(worlds.Action(item, index, f"slot-{index}"))
        y = int(observation.first_correct)
        briers.append((p - y) ** 2)
        switches += int(switched)
        chosen.append(item.id)
        observe(state, y, difficulty, True)
    probes = []
    for i in range(6):
        item = worlds.Item(f"sealed-{i}", "skill", f"transfer-{i % 2}", 0.5)
        obs, truth = world.probe(worlds.Action(item, steps + 7, item.id, practice=False))
        probes.append((int(obs.first_correct), truth.success_probability))
    return {
        "arm": arm,
        "seed": seed,
        "learner": learner,
        "family": family,
        "memory": memory,
        "mechanism": mechanism,
        "fresh_accuracy": mean(x for x, _ in probes),
        "fresh_expected_accuracy": mean(p for _, p in probes),
        "online_brier": mean(briers),
        "irt_selected_events": switches,
        "items_selected": chosen,
        "practice_actions": steps,
    }


def simulated_experiment(seeds=(9101, 9102, 9103), learners=30, steps=24, override_rules=None):
    if len(set(seeds)) != len(seeds) or not seeds or set(seeds) & {81234, 81235} or learners < 2:
        raise ValueError("distinct nonempty test seeds and at least two learners required")
    train = simulated_training()
    pfa, lkt = build_fits(train)
    development = simulation_trace(81235, 100, pfa, lkt, steps=steps)
    selected_rules, search = select_rules(development)
    rules = selected_rules if override_rules is None else override_rules
    runs = [
        simulate_arm(arm, seed, learner, family, memory, mechanism, pfa, lkt, rules, steps)
        for seed, family, memory, mechanism, learner, arm in itertools.product(
            seeds, FAMILIES, MEMORIES, MECHANISMS, range(learners), ARMS
        )
    ]
    grouped = defaultdict(dict)
    for row in runs:
        grouped[(row["seed"], row["family"], row["memory"], row["mechanism"], row["learner"])][row["arm"]] = row
    units = list(grouped.values())
    rng = random.Random(8302)
    intervals = {arm: [] for arm in ARMS}
    for _ in range(1000):
        sample = rng.choices(units, k=len(units))
        for arm in ARMS:
            intervals[arm].append(mean(x[arm]["fresh_accuracy"] - x["irt"]["fresh_accuracy"] for x in sample))
    summaries = []
    for arm in ARMS:
        group = [r for r in runs if r["arm"] == arm]
        interval = sorted(intervals[arm])
        summaries.append(
            {
                "arm": arm,
                "runs": len(group),
                "fresh_accuracy": mean(r["fresh_accuracy"] for r in group),
                "fresh_expected_accuracy": mean(r["fresh_expected_accuracy"] for r in group),
                "online_brier": mean(r["online_brier"] for r in group),
                "mean_irt_selected_events": mean(r["irt_selected_events"] for r in group),
                "fraction_learners_switched": mean(r["irt_selected_events"] > 0 for r in group),
                "paired_fresh_difference_vs_irt": mean(
                    x[arm]["fresh_accuracy"] - x["irt"]["fresh_accuracy"] for x in units
                ),
                "paired_fresh_difference_vs_irt_95": [interval[25], interval[974]],
            }
        )
    by_world = []
    for family, memory, mechanism, arm in itertools.product(FAMILIES, MEMORIES, MECHANISMS, ARMS):
        group = [
            r for r in runs if (r["family"], r["memory"], r["mechanism"], r["arm"]) == (family, memory, mechanism, arm)
        ]
        by_world.append(
            {
                "family": family,
                "memory": memory,
                "mechanism": mechanism,
                "arm": arm,
                "n": len(group),
                "fresh_accuracy": mean(r["fresh_accuracy"] for r in group),
                "fresh_expected_accuracy": mean(r["fresh_expected_accuracy"] for r in group),
                "online_brier": mean(r["online_brier"] for r in group),
                "fraction_switched": mean(r["irt_selected_events"] > 0 for r in group),
            }
        )
    return {
        "train_seed": 81234,
        "development_seed": 81235,
        "test_seeds": list(seeds),
        "learners_per_scenario": learners,
        "practice_actions": steps,
        "rules": rules,
        "rule_source": "simulation development" if override_rules is None else "separately supplied sensitivity rule",
        "simulation_development_selected_rules": selected_rules,
        "development_search": search,
        "summary": summaries,
        "by_world": by_world,
        "runs": runs,
        "limitations": [
            worlds.LIMITATIONS,
            "No proof or review activities occur: this isolates practice routing, not the full prototype loop.",
            "All actions have equal assumed cost; actual study minutes are not matched.",
            "Train and development use fixed-gain worlds; held-out test includes difficulty-sensitive stress worlds.",
            "Authored item labels are unvalidated and are treated as calibrated only as a sensitivity proxy.",
            "Fixed-gain worlds cannot distinguish learning from item difficulty; "
            "difficulty-sensitive gain is hand-specified.",
            "Bootstrap resamples learner-scenarios conditional on these seeds and worlds; "
            "generator and seed uncertainty omitted.",
            "No promotion from simulated fresh accuracy; use independent real learner policy data "
            "for causal conclusions.",
        ],
    }


def run(path, learners=30):
    return {
        "status": "exploratory; no production winner",
        "arms": ARMS,
        "real_fixed_log": real_experiment(path),
        "synthetic_closed_loop": simulated_experiment(learners=learners),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--learners", type=int, default=30)
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(run(args.forget_se, args.learners), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
