"""Fit simple memory predictors and test due-priority policies in toy worlds.

This is a simulated policy comparison, not a real-student learning experiment.
The HLR-style and logistic predictors are fitted on independent fixed schedules;
no current answer or latent simulator state enters scheduling.
"""

import argparse
import json
import math
from datetime import timedelta
from random import Random
from statistics import mean

from . import memory_models
from .review_benchmark import EPOCH
from .review_followup import interval, run_arm
from .worlds import Action, Item, World

FAMILIES = ("continuous", "competency", "memorizer", "no_learning")
MEMORIES = ("power", "mixture")


def histories(seeds, days=50, skills=8):
    """Generate fixed random opportunities independently from any tested policy."""
    histories_out = []
    for seed in seeds:
        for family in ("continuous", "competency"):
            for memory in MEMORIES:
                names = [f"skill-{i:03}" for i in range(skills)]
                world = World(
                    family,
                    seed,
                    "learner",
                    {s: 0.3 + 0.4 * i / max(1, skills - 1) for i, s in enumerate(names)},
                    memory=memory,
                )
                rng = Random(seed * 17 + (family == "competency") * 3 + (memory == "mixture"))
                next_day = {s: rng.randrange(1, 6) for s in names}
                events = {s: [] for s in names}
                for day in range(days):
                    for s in names:
                        if day != next_day[s]:
                            continue
                        obs, _ = world.step(Action(Item("practice-" + s, s, "practice"), day, f"{day}-{s}"))
                        learner = f"{seed}-{family}-{memory}-{s}"
                        events[s].append(
                            memory_models.Event(learner, s, EPOCH + timedelta(days=day), int(obs.first_correct))
                        )
                        next_day[s] += rng.randint(1, 10)
                histories_out.extend(v for v in events.values() if len(v) > 1)
    return histories_out


def fit_models(train, development, penalties=(0.001, 0.01, 0.1, 1.0)):
    if not train or not development:
        raise ValueError("nonempty train and development histories required")
    models, info = {}, {}
    for kind in ("hlr", "time_logistic"):
        candidates = [(penalty, memory_models.fit(train, kind, penalty=penalty)) for penalty in penalties]
        losses = {
            str(p): memory_models.compare({kind: model}, development)[kind]["log_loss"] for p, model in candidates
        }
        penalty, model = min(candidates, key=lambda pair: (losses[str(pair[0])], pair[0]))
        models[kind] = model
        info[kind] = {
            "penalty": penalty,
            "development_log_loss_by_penalty": losses,
            "coefficients": list(model.coefficients),
        }
    return models, info


def next_due(model, day, successes, failures, last, threshold=0.7, max_days=120):
    """Earliest integer day predicted below target, or a bounded far-future due date."""
    if successes + failures < 1 or not 0 < threshold < 1:
        raise ValueError("history and threshold required")
    for gap in range(1, max_days + 1):
        x = (1.0, math.log1p(successes), math.log1p(failures), float(last), math.log1p(gap))
        if model.predict(x, gap) <= threshold:
            return day + gap
    return day + max_days + 1


def run_model_arm(model, seed, family, memory, mode, skills=12, days=30, budget=2, delay=14):
    if mode not in ("due_only", "matched_spend") or not 0 < budget <= skills:
        raise ValueError("invalid mode or budget")
    names = [f"skill-{i:03}" for i in range(skills)]
    world = World(
        family, seed, "learner", {s: 0.3 + 0.4 * i / max(1, skills - 1) for i, s in enumerate(names)}, memory=memory
    )
    # Match the baseline's hypothetical successful proof immediately before day 0.
    counts = {s: [1, 0, 1] for s in names}
    due = dict.fromkeys(names, 0)
    practising = set()
    spent = early = remediation = backlog_sum = 0
    for day in range(days):
        available = set(names)
        for slot in range(budget):
            rem = sorted(available & practising)
            eligible = sorted(
                (s for s in available if s not in practising and due[s] <= day), key=lambda s: (due[s], s)
            )
            if rem:
                s, kind = rem[0], "remediation"
            elif eligible:
                s, kind = eligible[0], "review"
            elif mode == "matched_spend" and available:
                s, kind = min(available, key=lambda s: (due[s], s)), "early"
            else:
                break
            available.remove(s)
            obs, _ = world.step(Action(Item("practice-" + s, s, "practice"), day, f"practice-{day}-{slot}"))
            if kind == "remediation":
                practising.remove(s)
                counts[s] = [1, 0, 1]  # same assumed successful requalification as baseline
                due[s] = day + 1
                remediation += 1
            else:
                if kind == "early":
                    early += 1
                correct = int(obs.first_correct)
                counts[s][0] += correct
                counts[s][1] += 1 - correct
                counts[s][2] = correct
                if not correct:
                    practising.add(s)
                due[s] = next_due(model, day, *counts[s])
            spent += 1
        backlog_sum += sum(s not in practising and due[s] <= day for s in names)
    outcomes = []
    for s in names:
        for i in range(3):
            item = Item(f"assessment-{s}-{i}", s, "assessment")
            obs, truth = world.probe(Action(item, days - 1 + delay, item.id, feedback=False, practice=False))
            outcomes.append((obs.first_correct, truth.success_probability))
    return {
        "policy": model.kind,
        "seed": seed,
        "family": family,
        "memory": memory,
        "mode": mode,
        "available_budget": days * budget,
        "spent": spent,
        "unused": days * budget - spent,
        "early": early,
        "remediation": remediation,
        "backlog_days": backlog_sum,
        "fresh_accuracy": mean(o[0] for o in outcomes),
        "fresh_expected_accuracy": mean(o[1] for o in outcomes),
    }


def benchmark(
    train_seeds=tuple(range(100, 120)),
    dev_seeds=tuple(range(200, 210)),
    test_seeds=tuple(range(1000, 1020)),
    days=30,
    skills=12,
    budget=2,
):
    sets = [set(group) for group in (train_seeds, dev_seeds, test_seeds)]
    if (
        not all(sets)
        or len(sets[2]) < 2
        or any(len(s) != len(g) for s, g in zip(sets, (train_seeds, dev_seeds, test_seeds), strict=True))
        or sets[0] & sets[1]
        or sets[0] & sets[2]
        or sets[1] & sets[2]
    ):
        raise ValueError("unique, disjoint seed partitions and at least two test seeds required")
    train, dev = histories(train_seeds), histories(dev_seeds)
    models, fitting = fit_models(train, dev)
    runs = []
    for mode in ("due_only", "matched_spend"):
        for family in FAMILIES:
            for memory in MEMORIES:
                for seed in test_seeds:
                    runs.append(run_arm("d017", seed, family, memory, 1, mode, skills, days, budget))
                    runs.extend(
                        run_model_arm(model, seed, family, memory, mode, skills, days, budget)
                        for model in models.values()
                    )
    summary = []
    for mode in ("due_only", "matched_spend"):
        for family in FAMILIES:
            for memory in MEMORIES:
                subset = [r for r in runs if (r["mode"], r["family"], r["memory"]) == (mode, family, memory)]
                baseline = {r["seed"]: r for r in subset if r["policy"] == "d017"}
                for policy in ("d017", "hlr", "time_logistic"):
                    group = [r for r in subset if r["policy"] == policy]
                    row = {"mode": mode, "family": family, "memory": memory, "policy": policy}
                    for metric in ("fresh_accuracy", "spent", "early", "remediation", "backlog_days"):
                        row[metric] = interval([r[metric] for r in group])
                        row[metric + "_difference_vs_d017"] = interval(
                            [r[metric] - baseline[r["seed"]][metric] for r in group]
                        )
                    summary.append(row)
    return {
        "train_seeds": list(train_seeds),
        "development_seeds": list(dev_seeds),
        "test_seeds": list(test_seeds),
        "training_repeat_events": len(memory_models.examples(train)),
        "development_repeat_events": len(memory_models.examples(dev)),
        "fit": fitting,
        "settings": {
            "days": days,
            "skills": skills,
            "daily_budget": budget,
            "target": 0.7,
            "due_search_max_days": 120,
            "delay": 14,
        },
        "summary": summary,
        "limitations": [
            "Simulated outcomes and learning mechanisms are not validated on real students.",
            "D017 eligibility and remediation are approximations; each card starts hypothetically proven.",
            "HLR-style uses Bernoulli loss; logistic predictor is not a complete DAS3H implementation.",
            "Due threshold 0.7 and search horizon are illustrative and not tuned or validated.",
            "Due-only does not match spend; matched-spend forces early reviews at assumed equal cost.",
            "Paired intervals resample seeds, not worlds; generators and policies may be misspecified.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with open(args.output, "w", encoding="utf8") as file:
        json.dump(benchmark(), file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
