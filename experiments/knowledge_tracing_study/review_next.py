"""Exploratory observation-only recall ranking in the synthetic review simulator.

These policies extend the fitted HLR-style and time-logistic controls in Step
Five of the supplied plan; they are not an optimal
scheduler, a full DAS3H implementation, or a validated model of learning.
"""

import argparse
import json
import math
from statistics import mean

from . import memory_models
from .review_followup import interval, run_arm
from .review_memory_followup import FAMILIES, MEMORIES, fit_models, histories, next_due, run_model_arm
from .worlds import LIMITATIONS, Action, Item, World

POLICIES = ("d017", "fsrs_stock", "hlr", "time_logistic", "hlr_recall_rank", "time_logistic_recall_rank")
METRICS = ("fresh_accuracy", "fresh_expected_accuracy", "spent", "unused", "early", "remediation", "backlog_days")


def recall(model, counts, gap):
    """Predicted response probability from prior answers, never current truth."""
    successes, failures, last = counts
    gap = max(1, gap)
    features = (1.0, math.log1p(successes), math.log1p(failures), float(last), math.log1p(gap))
    return model.predict(features, gap)


def run_ranked(model, seed, family, memory, mode, skills=12, days=30, budget=2, delay=14):
    """Rank eligible reviews by lowest predicted recall; remediation comes first."""
    if mode not in ("due_only", "matched_spend") or not 0 < budget <= skills or days <= 0 or delay < 0:
        raise ValueError("invalid mode, budget, days or delay")
    names = [f"skill-{i:03}" for i in range(skills)]
    world = World(
        family, seed, "learner", {s: 0.3 + 0.4 * i / max(1, skills - 1) for i, s in enumerate(names)}, memory=memory
    )
    counts = {s: [1, 0, 1] for s in names}
    last_day = dict.fromkeys(names, -1)
    due = dict.fromkeys(names, 0)
    practising = set()
    spent = early = remediation = backlog = 0
    for day in range(days):
        available = set(names)
        for slot in range(budget):
            rem = sorted(available & practising)
            eligible = [s for s in available if s not in practising and due[s] <= day]
            if rem:
                skill, kind = rem[0], "remediation"
            elif eligible:
                skill = min(eligible, key=lambda s: (recall(model, counts[s], day - last_day[s]), due[s], s))
                kind = "review"
            elif mode == "matched_spend" and available:
                skill = min(available, key=lambda s: (due[s], s))
                kind = "early"
            else:
                break
            available.remove(skill)
            obs, _ = world.step(Action(Item("practice-" + skill, skill, "practice"), day, f"practice-{day}-{slot}"))
            if kind == "remediation":
                practising.remove(skill)
                counts[skill] = [1, 0, 1]
                due[skill] = day + 1
                remediation += 1
            else:
                early += int(kind == "early")
                correct = int(obs.first_correct)
                counts[skill][0] += correct
                counts[skill][1] += 1 - correct
                counts[skill][2] = correct
                if not correct:
                    practising.add(skill)
                due[skill] = next_due(model, day, *counts[skill])
            last_day[skill] = day
            spent += 1
        backlog += sum(s not in practising and due[s] <= day for s in names)
    outcomes = []
    for skill in names:
        for i in range(3):
            item = Item(f"assessment-{skill}-{i}", skill, "assessment")
            obs, truth = world.probe(Action(item, days - 1 + delay, item.id, feedback=False, practice=False))
            outcomes.append((obs.first_correct, truth.success_probability))
    return {
        "policy": model.kind + "_recall_rank",
        "seed": seed,
        "family": family,
        "memory": memory,
        "mode": mode,
        "available_budget": days * budget,
        "spent": spent,
        "unused": days * budget - spent,
        "early": early,
        "remediation": remediation,
        "backlog_days": backlog,
        "fresh_accuracy": mean(o[0] for o in outcomes),
        "fresh_expected_accuracy": mean(o[1] for o in outcomes),
    }


def benchmark(
    train_seeds=tuple(range(100, 120)),
    dev_seeds=tuple(range(200, 210)),
    test_seeds=tuple(range(3000, 3020)),
    days=30,
    skills=12,
    budget=2,
):
    groups = [tuple(g) for g in (train_seeds, dev_seeds, test_seeds)]
    sets = [set(g) for g in groups]
    if (
        not all(sets)
        or len(sets[2]) < 2
        or any(len(s) != len(g) for s, g in zip(sets, groups, strict=True))
        or any(sets[i] & sets[j] for i in range(3) for j in range(i + 1, 3))
    ):
        raise ValueError("unique disjoint train, development and at least two test seeds required")
    if not 0 < budget <= skills or days <= 0:
        raise ValueError("invalid budget, skills or days")
    train, dev = histories(groups[0]), histories(groups[1])
    models, fit = fit_models(train, dev)
    runs = []
    for mode in ("due_only", "matched_spend"):
        for family in FAMILIES:
            for memory in MEMORIES:
                for seed in groups[2]:
                    runs.extend(
                        run_arm(p, seed, family, memory, 1, mode, skills, days, budget) for p in ("d017", "fsrs_stock")
                    )
                    runs.extend(
                        run_model_arm(m, seed, family, memory, mode, skills, days, budget) for m in models.values()
                    )
                    runs.extend(
                        run_ranked(m, seed, family, memory, mode, skills, days, budget) for m in models.values()
                    )
    summary = []
    for mode in ("due_only", "matched_spend"):
        for family in FAMILIES:
            for memory in MEMORIES:
                subset = [r for r in runs if (r["mode"], r["family"], r["memory"]) == (mode, family, memory)]
                baseline = {r["seed"]: r for r in subset if r["policy"] == "d017"}
                for policy in POLICIES:
                    group = [r for r in subset if r["policy"] == policy]
                    row = {"mode": mode, "family": family, "memory": memory, "policy": policy}
                    for metric in METRICS:
                        row[metric] = interval([r[metric] for r in group])
                        row[metric + "_difference_vs_d017"] = interval(
                            [r[metric] - baseline[r["seed"]][metric] for r in group]
                        )
                    summary.append(row)
    return {
        "config": {
            "train_seeds": groups[0],
            "development_seeds": groups[1],
            "test_seeds": groups[2],
            "days": days,
            "skills": skills,
            "daily_budget": budget,
            "delay": 14,
            "target": 0.7,
        },
        "training_repeat_events": len(memory_models.examples(train)),
        "development_repeat_events": len(memory_models.examples(dev)),
        "fit": fit,
        "summary": summary,
        "runs": [{k: v for k, v in r.items() if k != "daily"} for r in runs],
        "limitations": [
            LIMITATIONS,
            "Synthetic only; no validated real-student or causal learning claims.",
            "D017, eligibility and remediation are approximations: hypothetical proven starts and assumed "
            "successful requalification even if remediation fails.",
            "HLR-style uses Bernoulli loss; time-logistic is not DAS3H. Recall ranking is a heuristic, "
            "not an expected learning gain or optimal policy.",
            "Threshold 0.7 and 120-day search are illustrative. FSRS stock uses its existing 0.9 target; "
            "comparisons include that difference.",
            "Due-only matches available budget, not actual spend. Matched-spend fills with early practice "
            "and assumes unit equal costs.",
            "Training uses continuous and competency worlds only; test seeds are held out, but world families "
            "and mechanisms are not.",
            "Paired bootstrap intervals resample seeds within a fixed world, not world uncertainty; "
            "policy-dependent practice changes random draws.",
            "Fresh probes are independent non-learning simulated assessments, not real delayed tests.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with open(args.output, "w", encoding="utf8") as out:
        json.dump(benchmark(), out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
