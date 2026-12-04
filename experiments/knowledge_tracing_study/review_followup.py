"""Synthetic review follow-up; run with the project venv, not a live policy.

All arms start with the same hypothetical proven cards. A failed review makes
one practising until an assumed successful remediation on the next opportunity;
this is an explicit approximation, not a reproduction of the complete engine.
"""

import argparse
import json
import math
from datetime import timedelta
from random import Random
from statistics import mean

from experiments.knowledge_tracing_study.review_benchmark import DEFAULT_WEIGHTS, EPOCH
from experiments.knowledge_tracing_study.worlds import LIMITATIONS, Action, Item, World
from experiments.prototype_2.memory import AGAIN, GOOD, Fsrs

POLICIES = ("d017", "fsrs_stock", "fsrs_fitted", "round_robin")
RUNGS = (1, 3, 7, 14, 30, 60, 120)


def training_histories(seeds, skills=8, days=30):
    """Random fixed-gap collection, independent of the evaluated policies."""
    histories = []
    for seed in seeds:
        names = [f"skill-{i:03}" for i in range(skills)]
        world = World(
            "continuous", seed, "learner", {s: 0.3 + 0.4 * i / max(1, skills - 1) for i, s in enumerate(names)}
        )
        cards = {s: [] for s in names}
        for day in range(days):
            for i, s in enumerate(names):
                if (day + i) % 3 == 0:
                    item = Item("practice-" + s, s, "practice")
                    obs, _ = world.step(Action(item, day, f"train-{day}-{s}"))
                    cards[s].append((day, obs.first_correct))
        histories.extend(cards.values())
    return histories


def fit_scale(histories, candidates=(0.25, 0.5, 1.0, 2.0, 4.0)):
    """Fit FSRS stability scale by pre-answer log loss on repeat observations.

    The engine's p_correct assumes a .25 guess and .05 slip rate; these are
    misspecified in these worlds. First observations initialize state only.
    """
    if not histories or not any(len(h) > 1 for h in histories):
        raise ValueError("repeat observations required")
    scores = {}
    for scale in candidates:
        if scale <= 0 or not math.isfinite(scale):
            raise ValueError("invalid scale")
        fsrs = Fsrs(DEFAULT_WEIGHTS, scale=scale)
        losses = []
        for history in histories:
            state = None
            previous = -1
            for day, correct in history:
                if day <= previous:
                    raise ValueError("histories must have strictly increasing days")
                at = EPOCH + timedelta(days=day)
                grade = GOOD if correct else AGAIN
                if state:
                    p = 0.25 + 0.7 * fsrs.recall_at(state, at)
                    losses.append(-math.log(p if correct else 1 - p))
                    state = fsrs.review(state, grade, at)
                else:
                    state = fsrs.start(grade, at)
                previous = day
        scores[scale] = mean(losses)
    best = min(scores, key=lambda x: (scores[x], x))
    return {
        "scale": best,
        "train_log_loss": scores[best],
        "candidates": scores,
        "repeat_events": sum(max(0, len(h) - 1) for h in histories),
    }


def run_arm(policy, seed, family, memory, scale, mode, skills=12, days=30, budget=2, delay=14):
    if policy not in POLICIES or mode not in ("due_only", "matched_spend") or not 0 < budget <= skills:
        raise ValueError("invalid policy, mode or budget")
    names = [f"skill-{i:03}" for i in range(skills)]
    world = World(
        family, seed, "learner", {s: 0.3 + 0.4 * i / max(1, skills - 1) for i, s in enumerate(names)}, memory=memory
    )
    fsrs = Fsrs(DEFAULT_WEIGHTS, scale=scale if policy == "fsrs_fitted" else 1.0)
    # Hypothetical proof immediately before day 0: first review due on day 0.
    states = {s: fsrs.start(GOOD, EPOCH - timedelta(days=1)) for s in names}
    due = dict.fromkeys(names, 0.0)
    rung = dict.fromkeys(names, 0)
    practising = set()
    spent = early = remediation = backlog_sum = 0
    daily = []
    for day in range(days):
        available = set(names)
        due_count = sum(s not in practising and due[s] <= day for s in names)
        day_spent = day_early = day_remediation = 0
        for slot in range(budget):
            # An assumed remediation is a separate activity, not a review.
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
            item = Item("practice-" + s, s, "practice")
            obs, _ = world.step(Action(item, day, f"practice-{day}-{slot}"))
            if kind == "remediation":
                # Assumed successful requalification regardless of the observed answer.
                practising.remove(s)
                rung[s] = 0
                due[s] = day + 1
                states[s] = fsrs.start(GOOD, EPOCH + timedelta(days=day))
                remediation += 1
                day_remediation += 1
            else:
                if kind == "early":
                    early += 1
                    day_early += 1
                if not obs.first_correct:
                    practising.add(s)
                if policy == "d017":
                    rung[s] = min(rung[s] + 1, 6) if obs.first_correct else 0
                    due[s] = day + RUNGS[rung[s]]
                elif policy == "round_robin":
                    due[s] = day + 1
                else:
                    at = EPOCH + timedelta(days=day)
                    states[s] = fsrs.review(states[s], GOOD if obs.first_correct else AGAIN, at)
                    due[s] = (fsrs.due_at(states[s], 0.9) - EPOCH).total_seconds() / 86400
            spent += 1
            day_spent += 1
        backlog = sum(s not in practising and due[s] <= day for s in names)
        backlog_sum += backlog
        daily.append(
            {
                "day": day,
                "due_before": due_count,
                "spent": day_spent,
                "early": day_early,
                "remediation": day_remediation,
                "backlog": backlog,
            }
        )
    outcomes = []
    for s in names:
        for i in range(3):
            item = Item(f"assessment-{s}-{i}", s, "assessment")
            obs, truth = world.probe(Action(item, days - 1 + delay, item.id, feedback=False, practice=False))
            outcomes.append((obs.first_correct, truth.success_probability))
    return {
        "policy": policy,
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
        "fresh_accuracy": mean(x[0] for x in outcomes),
        "fresh_expected_accuracy": mean(x[1] for x in outcomes),
        "daily": daily,
    }


def interval(values, seed=789, samples=2000):
    """Paired percentile bootstrap, resampling whole independent seed runs."""
    if not values:
        raise ValueError("empty values")
    rng = Random(seed)
    draws = sorted(mean(rng.choices(values, k=len(values))) for _ in range(samples))
    return {
        "mean": mean(values),
        "ci95": [draws[int(0.025 * samples)], draws[int(0.975 * samples)]],
        "n_seeds": len(values),
    }


def benchmark(train_seeds=tuple(range(100, 120)), test_seeds=tuple(range(1000, 1020)), days=30, skills=12, budget=2):
    train_seeds, test_seeds = tuple(train_seeds), tuple(test_seeds)
    if (
        not train_seeds
        or len(test_seeds) < 2
        or len(set(train_seeds)) != len(train_seeds)
        or len(set(test_seeds)) != len(test_seeds)
        or set(train_seeds) & set(test_seeds)
    ):
        raise ValueError("unique disjoint training and at least two test seeds required")
    fit = fit_scale(training_histories(train_seeds))
    runs = [
        run_arm(p, seed, family, memory, fit["scale"], mode, skills, days, budget)
        for mode in ("due_only", "matched_spend")
        for family in ("continuous", "competency", "memorizer", "no_learning")
        for memory in ("power", "mixture")
        for seed in test_seeds
        for p in POLICIES
    ]
    summary = []
    for mode in ("due_only", "matched_spend"):
        for family in ("continuous", "competency", "memorizer", "no_learning"):
            for memory in ("power", "mixture"):
                subset = [r for r in runs if (r["mode"], r["family"], r["memory"]) == (mode, family, memory)]
                baseline = {r["seed"]: r for r in subset if r["policy"] == "d017"}
                for policy in POLICIES:
                    group = [r for r in subset if r["policy"] == policy]
                    entry = {"mode": mode, "family": family, "memory": memory, "policy": policy}
                    for metric in (
                        "fresh_accuracy",
                        "fresh_expected_accuracy",
                        "spent",
                        "early",
                        "remediation",
                        "backlog_days",
                    ):
                        entry[metric] = interval([r[metric] for r in group])
                        entry[metric + "_difference_vs_d017"] = interval(
                            [r[metric] - baseline[r["seed"]][metric] for r in group]
                        )
                    summary.append(entry)
    return {
        "config": {
            "train_seeds": train_seeds,
            "test_seeds": test_seeds,
            "skills": skills,
            "days": days,
            "budget": budget,
            "delay": 14,
        },
        "fit": fit,
        "summary": summary,
        "runs": runs,
        "limitations": [
            LIMITATIONS,
            "Synthetic only: no evidence of real student learning or causal superiority.",
            (
                "D017 ladder and review eligibility are approximated; hypothetical"
                " proven starts, single-leaf cards, assumed remediation and early "
                "reviews are not full engine behavior."
            ),
            (
                "Due-only matches available budget, not spend. Matched-spend "
                "forces early reviews and includes remediation; unit costs are "
                "assumed equal."
            ),
            (
                "Fit estimates one FSRS scale from continuous/power synthetic "
                "training histories, not all FSRS weights. Selection and "
                "evaluation seeds are disjoint; seeds are not held-out world "
                "families."
            ),
            (
                "Bootstrap resamples seeds within each family and memory; "
                "intervals do not capture generator uncertainty. Noise shares "
                "assessment draws but practice draws depend on chosen item and "
                "slot."
            ),
            "Fresh probes do not alter scheduling; outcomes are hand-specified simulator probabilities and responses.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = benchmark()
    with open(args.output, "w", encoding="utf8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
