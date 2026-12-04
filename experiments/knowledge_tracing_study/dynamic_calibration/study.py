"""Accumulating item calibration and LKT-to-IRT routing comparison.

The environment imports no tested algorithm. Independent background learners
provide frozen item snapshots as data accumulate; evaluation learners and final
assessment items never enter calibration. These are unvalidated synthetic worlds.
"""

import argparse
import hashlib
import itertools
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev

from ..forget_se import load
from ..predictors import Counts, LaplaceIRT, fit_counts
from ..replay import sequences, split
from .calibration import MILESTONES, generate
from .environment import Environment

FAMILIES = ("rasch", "nonlinear", "memorizer")
TRAIN_FAMILIES = ("rasch", "nonlinear")
ARMS = ("lkt", "irt", "selected_hybrid", "handoff_sensitivity")
# Each non-null rule requires current item exposure, past calibrated evidence,
# and posterior concentration. The first option explicitly permits never switching.
RULES = (None, (3, 2, 0.8), (6, 2, 0.8), (6, 4, 0.7), (10, 2, 0.8), (10, 4, 0.7))
STEPS = 24


def train_base_rate(path):
    histories, exclusions = sequences(load(path))
    y = [e.binary_outcome for (learner, _), seq in histories.items() if split(learner) == "train" for e in seq]
    if not y:
        raise ValueError("real training split is empty")
    return {
        "score_one_rate": mean(y),
        "training_events": len(y),
        "exclusions": exclusions,
        "source_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
    }


def fidelity_marginal(path, synthetic_data):
    """Descriptive held-out marginal check; not a simulator acceptance gate."""
    histories, _ = sequences(load(path))
    users = defaultdict(list)
    for (learner, _), seq in histories.items():
        if split(learner) == "test":
            users[learner].extend(seq)
    real = [
        mean(e.binary_outcome for e in sorted(events, key=lambda e: e.source_order_token)[:6])
        for events in users.values()
        if len(events) >= 6
    ]
    comparisons = []
    for data in synthetic_data:
        grouped = defaultdict(list)
        for event in data["background_events"]:
            grouped[event["learner"]].append(event["answer"])
        proportions = [mean(answers[:6]) for answers in grouped.values() if len(answers) >= 6]
        comparisons.append(
            {
                "seed": data["seed"],
                "family": data["family"],
                "learners": len(proportions),
                "mean_first_six_score": mean(proportions),
                "sd_first_six_score": pstdev(proportions),
            }
        )
    return {
        "real_test_learners_with_six_events": len(real),
        "real_mean_first_six_score": mean(real),
        "real_sd_first_six_score": pstdev(real),
        "synthetic_background": comparisons,
        "limitations": "Only one response-rate summary, not evidence of sequence, skill, learning or policy fidelity.",
    }


def stage_for(step):
    return min(step // (STEPS // len(MILESTONES)), len(MILESTONES) - 1)


def replay_irt(history, snapshot):
    """Rebuild IRT state when a new frozen item snapshot becomes available."""
    model = LaplaceIRT(0.55)
    for item, answer in history:
        model.observe(answer, snapshot.difficulties[item], 0.0)
    return model


def ready(rule, history, snapshot, item, variance):
    if rule is None:
        return False
    minimum_item_exposures, minimum_ready_answers, max_variance = rule
    calibrated = sum(snapshot.counts[prior_item] >= minimum_item_exposures for prior_item, _ in history)
    return (
        snapshot.counts[item] >= minimum_item_exposures
        and calibrated >= minimum_ready_answers
        and variance <= max_variance
    )


def random_histories(seed, family, base_rate, snapshots, learners, prefix):
    """Fixed random exposure sequences; record only past-calibrated item features."""
    world = Environment(seed, family, base_rate=base_rate)
    bank = world.practice_items()
    histories = []
    for learner in range(learners):
        name = f"{prefix}-{learner}"
        world.initial(name)
        choices = list(bank)
        random.Random(f"{seed}:{family}:{name}:order").shuffle(choices)
        history = []
        for i, item in enumerate(choices):
            snapshot = snapshots[stage_for(i)]
            obs = world.response(name, item, i)
            history.append((item, snapshot.difficulties[item], obs.correct))
        histories.append(history)
    return histories


def fit_lkt(training):
    histories = [[(difficulty, 0.0, outcome) for _, difficulty, outcome in history] for history in training]
    return fit_counts(histories, recent=True, iterations=300)


def fixed_trace(histories, snapshots, coefficients):
    output = []
    for learner, history in enumerate(histories):
        lkt = Counts(coefficients, recent=True)
        evidence = []
        irt = None
        version = None
        for step, (item, _, outcome) in enumerate(history):
            snapshot = snapshots[stage_for(step)]
            if snapshot.version != version:
                irt = replay_irt(evidence, snapshot)
                version = snapshot.version
            difficulty = snapshot.difficulties[item]
            output.append(
                {
                    "learner": learner,
                    "step": step,
                    "item": item,
                    "outcome": outcome,
                    "lkt": lkt.predict(difficulty, 0),
                    "irt": irt.predict(difficulty, 0),
                    "variance": irt.variance,
                    "exposures": snapshot.counts[item],
                    "history_counts": [snapshot.counts[old] for old, _ in evidence],
                }
            )
            lkt.observe(outcome)
            irt.observe(outcome, difficulty, 0)
            evidence.append((item, outcome))
    return output


def trace_uses_irt(row, rule):
    if rule is None:
        return False
    n_item, n_history, max_variance = rule
    return (
        row["exposures"] >= n_item
        and sum(n >= n_item for n in row["history_counts"]) >= n_history
        and row["variance"] <= max_variance
    )


def select_rule(development):
    if not development:
        raise ValueError("empty development data")
    records = []
    for rule in RULES:
        scores = [(r["irt"] if trace_uses_irt(r, rule) else r["lkt"]) for r in development]
        brier = mean((p - r["outcome"]) ** 2 for p, r in zip(scores, development, strict=True))
        records.append(
            {"rule": rule, "brier": brier, "switch_fraction": mean(trace_uses_irt(r, rule) for r in development)}
        )
    selected = min(records, key=lambda x: x["brier"])
    forced = min(records[1:], key=lambda x: x["brier"])
    return selected["rule"], forced["rule"], records


def evaluate_log(traces, rule, forced):
    rows = []
    for arm in ARMS:
        pairs = []
        switches = 0
        for r in traces:
            use_irt = (
                arm == "irt"
                or (arm == "selected_hybrid" and trace_uses_irt(r, rule))
                or (arm == "handoff_sensitivity" and trace_uses_irt(r, forced))
            )
            switches += int(use_irt and arm.endswith(("hybrid", "sensitivity")))
            pairs.append((r["irt"] if use_irt else r["lkt"], r["outcome"]))
        rows.append(
            {
                "arm": arm,
                "events": len(pairs),
                "brier": mean((p - y) ** 2 for p, y in pairs),
                "log_loss": mean(
                    -(y * math.log(max(p, 1e-12)) + (1 - y) * math.log(max(1 - p, 1e-12))) for p, y in pairs
                ),
                "switched_events": switches,
            }
        )
    stages = []
    for stage in range(len(MILESTONES)):
        subset = [row for row in traces if stage_for(row["step"]) == stage]
        stages.append(
            {
                "stage": stage,
                "background_learners": MILESTONES[stage],
                "events": len(subset),
                "lkt_brier": mean((r["lkt"] - r["outcome"]) ** 2 for r in subset),
                "irt_brier": mean((r["irt"] - r["outcome"]) ** 2 for r in subset),
            }
        )
    return {"arms": rows, "by_stage": stages}


def run_policy(seed, family, base_rate, snapshots, coefficients, learner, arm, selected, forced):
    world = Environment(seed, family, base_rate=base_rate)
    name = f"test-{learner}"
    world.initial(name)
    pool = list(world.practice_items())
    history, lkt = [], Counts(coefficients, recent=True)
    version = None
    irt, switches, briers = None, 0, []
    selected_items = []
    event_trace = []
    for step in range(STEPS):
        snapshot = snapshots[stage_for(step)]
        if snapshot.version != version:
            irt = replay_irt(history, snapshot)
            version = snapshot.version
        rule = selected if arm == "selected_hybrid" else forced if arm == "handoff_sensitivity" else None

        def pick_score(item, rule=rule, snapshot=snapshot, irt=irt):
            use_irt = arm == "irt" or (
                arm in ("selected_hybrid", "handoff_sensitivity") and ready(rule, history, snapshot, item, irt.variance)
            )
            p = irt.predict(snapshot.difficulties[item], 0) if use_irt else lkt.predict(snapshot.difficulties[item], 0)
            return abs(p - 0.7), item

        item = min(pool, key=pick_score)
        pool.remove(item)
        use_irt = arm == "irt" or (
            arm in ("selected_hybrid", "handoff_sensitivity") and ready(rule, history, snapshot, item, irt.variance)
        )
        p = irt.predict(snapshot.difficulties[item], 0) if use_irt else lkt.predict(snapshot.difficulties[item], 0)
        obs = world.response(name, item, step)
        briers.append((p - obs.correct) ** 2)
        event_trace.append(
            {
                "step": step,
                "item": item,
                "answer": obs.correct,
                "prediction": p,
                "irt_used": use_irt,
                "snapshot_version": snapshot.version,
                "difficulty": snapshot.difficulties[item],
                "background_item_exposures": snapshot.counts[item],
            }
        )
        switches += int(use_irt and arm in ("selected_hybrid", "handoff_sensitivity"))
        lkt.observe(obs.correct)
        irt.observe(obs.correct, snapshot.difficulties[item], 0)
        history.append((item, obs.correct))
        selected_items.append(item)
    probes = world.assessment_items()
    fresh = [world.response(name, item, STEPS + 7, practice=False).correct for item in probes]
    expected = [world.assessment_probability(name, item) for item in probes]
    return {
        "seed": seed,
        "family": family,
        "learner": learner,
        "arm": arm,
        "fresh_accuracy": mean(fresh),
        "fresh_expected_accuracy": mean(expected),
        "online_brier": mean(briers),
        "switch_count": switches,
        "selected_items": selected_items,
        "event_trace": event_trace,
        "fresh_outcomes": fresh,
    }


def benchmark(path, test_seeds=(9301, 9302, 9303), learners=60):
    if not test_seeds or len(set(test_seeds)) != len(test_seeds) or learners < 2 or set(test_seeds) & {8101, 8201}:
        raise ValueError("invalid test seeds or learner count")
    base = train_base_rate(path)
    rate = base["score_one_rate"]
    training = []
    for family in TRAIN_FAMILIES:
        snapshots, _ = generate(8101, family, rate)
        training.extend(random_histories(8101, family, rate, snapshots, 80, "train"))
    coefficients = fit_lkt(training)
    development = []
    for family in TRAIN_FAMILIES:
        snapshots, _ = generate(8201, family, rate)
        development.extend(
            fixed_trace(random_histories(8201, family, rate, snapshots, 80, "dev"), snapshots, coefficients)
        )
    selected, forced, search = select_rule(development)
    runs = []
    logs = []
    calibration_quality = []
    synthetic_data = []
    for seed, family in itertools.product(test_seeds, FAMILIES):
        snapshots, quality, background = generate(seed, family, rate, include_events=True)
        calibration_quality.extend({"seed": seed, "family": family, **row} for row in quality)
        fixed = random_histories(seed, family, rate, snapshots, learners, "logtest")
        trace = fixed_trace(fixed, snapshots, coefficients)
        logs.append(
            {
                "seed": seed,
                "family": family,
                **evaluate_log(trace, selected, forced),
            }
        )
        synthetic_data.append(
            {
                "seed": seed,
                "family": family,
                "background_events": [{"learner": u, "item": item, "answer": y} for u, item, y in background],
                "snapshots": [
                    {
                        "version": s.version,
                        "background_learners": s.background_learners,
                        "difficulties": s.difficulties,
                        "counts": s.counts,
                    }
                    for s in snapshots
                ],
                "fixed_log_events": trace,
            }
        )
        runs.extend(
            run_policy(seed, family, rate, snapshots, coefficients, learner, arm, selected, forced)
            for learner, arm in itertools.product(range(learners), ARMS)
        )
    grouped = defaultdict(dict)
    for r in runs:
        grouped[(r["seed"], r["family"], r["learner"])][r["arm"]] = r
    summary = []
    for family in (*FAMILIES, "equal_world_average"):
        units = [v for (_, world, _), v in grouped.items() if family == "equal_world_average" or world == family]
        rng = random.Random(8721)
        intervals = {a: [] for a in ARMS}
        for _ in range(1000):
            sample = rng.choices(units, k=len(units))
            for arm in ARMS:
                intervals[arm].append(mean(u[arm]["fresh_accuracy"] - u["lkt"]["fresh_accuracy"] for u in sample))
        for arm in ARMS:
            subset = [r for r in runs if r["arm"] == arm and (family == "equal_world_average" or r["family"] == family)]
            row = {
                "family": family,
                "arm": arm,
                "learners": len(subset),
                "fresh_accuracy": mean(r["fresh_accuracy"] for r in subset),
                "fresh_expected_accuracy": mean(r["fresh_expected_accuracy"] for r in subset),
                "online_brier": mean(r["online_brier"] for r in subset),
                "switched_fraction": mean(r["switch_count"] > 0 for r in subset),
                "mean_switch_count": mean(r["switch_count"] for r in subset),
            }
            ordered = sorted(intervals[arm])
            row["paired_fresh_difference_vs_lkt_95"] = [ordered[25], ordered[974]]
            summary.append(row)
    return {
        "status": "exploratory synthetic comparison, not validated for real learners",
        "real_training_summary": base,
        "design": {
            "families": FAMILIES,
            "training_families": TRAIN_FAMILIES,
            "heldout_family": "memorizer",
            "training_seed": 8101,
            "development_seed": 8201,
            "test_seeds": test_seeds,
            "learners_per_seed_per_world": learners,
            "steps": STEPS,
            "item_count": 24,
            "fresh_assessment_items": 12,
            "calibration_background_learners": MILESTONES,
            "practice_steps_per_snapshot": STEPS // len(MILESTONES),
            "calibration": "background-only joint 1PL MAP; new frozen snapshot every four steps",
            "budget": "same 24 practice opportunities; no proof, review, or measured minutes",
        },
        "lkt_coefficients": coefficients,
        "development": {
            "events": len(development),
            "selected_rule": selected,
            "best_nonnull_sensitivity_rule": forced,
            "candidates": search,
        },
        "calibration_quality": calibration_quality,
        "fixed_log_results": logs,
        "synthetic_data": synthetic_data,
        "fidelity_marginal": fidelity_marginal(path, synthetic_data),
        "closed_loop_summary": summary,
        "runs": runs,
        "limitations": [
            "The simulator is independent of candidate code but its response and learning mechanisms "
            "are hand-specified.",
            "Only the FORGET-SE training response rate informs synthetic parameters; no temporal, transfer, "
            "causal or joint-distribution fidelity is established.",
            "Background calibration learners follow random exposure; test learner events do not update "
            "the background calibration.",
            "Joint 1PL item calibration is potentially misspecified for nonlinear and memorizer worlds; "
            "IRT-matched world favors IRT assumptions.",
            "Handoff thresholds and candidate score weights are exploratory; selected on synthetic development "
            "prediction, not validated real learning.",
            "Matched opportunity count is not measured study time; proof and FSRS are not simulated.",
            "Learner bootstrap is conditional on three seeds and fixed world families "
            "and ignores generator uncertainty.",
            "FORGET-SE score and numeric ordering semantics are not independently verified.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--learners", type=int, default=60)
    args = parser.parse_args()
    Path(args.output).write_text(
        json.dumps(benchmark(args.forget_se, learners=args.learners), indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
