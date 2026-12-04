"""Exploratory, order-independent observation fidelity for FORGET-SE and toy worlds.

Run with ``python -m experiments.knowledge_tracing_study.fidelity --forget-se PATH
--output REPORT.json``. Synthetic schedules are resampled from training learners;
they are not inferred chronological trajectories or real learner knowledge.
"""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from . import forget_se, worlds
from .replay import split


def summarize(events):
    """Summarize observed scores and learner-level, order-independent quantities."""
    learners = defaultdict(list)
    for event in events:
        learners[event.learner].append(event)
    score_counts = Counter("partial" if e.binary_outcome is None else str(e.binary_outcome) for e in events)
    metrics = {
        "events_per_learner": [],
        "items_per_learner": [],
        "skills_per_learner": [],
        "repeated_item_fraction": [],
        "binary_success_rate_per_learner": [],
    }
    for rows in learners.values():
        n = len(rows)
        items = len({e.item for e in rows})
        binary = [e.binary_outcome for e in rows if e.binary_outcome is not None]
        metrics["events_per_learner"].append(n)
        metrics["items_per_learner"].append(items)
        metrics["skills_per_learner"].append(len({e.skill for e in rows}))
        metrics["repeated_item_fraction"].append((n - items) / n)
        if binary:
            metrics["binary_success_rate_per_learner"].append(sum(binary) / len(binary))
    return {
        "learners": len(learners),
        "events": len(events),
        "score_counts": {k: score_counts[k] for k in ("0", "1", "partial")},
        "score_distribution": sorted(float(e.score) for e in events),
        "learner_distributions": {k: sorted(v) for k, v in metrics.items()},
    }


def wasserstein(a, b):
    """Empirical one-dimensional Wasserstein distance; None for missing samples."""
    if not a or not b:
        return None
    a, b = sorted(a), sorted(b)
    points = sorted(set(a + b))
    i = j = 0
    result = 0.0
    for left, right in zip(points, points[1:], strict=False):
        while i < len(a) and a[i] <= left:
            i += 1
        while j < len(b) and b[j] <= left:
            j += 1
        result += abs(i / len(a) - j / len(b)) * (right - left)
    return result


def compare(reference, candidate):
    """Compare empirical distributions, retaining sample sizes and undefined values."""
    a, b = reference["score_counts"], candidate["score_counts"]
    na, nb = sum(a.values()), sum(b.values())
    tv = sum(abs(a[k] / na - b[k] / nb) for k in a) / 2 if na and nb else None
    return {
        "score_category_total_variation": tv,
        "score_wasserstein": wasserstein(reference["score_distribution"], candidate["score_distribution"]),
        "learner_wasserstein": {
            name: {
                "distance": wasserstein(values, candidate["learner_distributions"][name]),
                "reference_n": len(values),
                "candidate_n": len(candidate["learner_distributions"][name]),
            }
            for name, values in reference["learner_distributions"].items()
        },
    }


def generate(train, count, seed, family):
    """Resample training learner bags, shuffle them, and retain only observations."""
    if not train or count < 1:
        raise ValueError("synthetic generation requires training events and positive learner count")
    grouped = defaultdict(list)
    for event in train:
        grouped[event.learner].append(event)
    bags = [grouped[k] for k in sorted(grouped)]
    rng = random.Random(seed)
    generated = []
    for number in range(count):
        rows = list(rng.choice(bags))
        rng.shuffle(rows)
        learner = f"synthetic-{number}"
        skills = {skill: rng.random() for skill in sorted({e.skill for e in rows})}
        world = worlds.World(family, seed, learner, skills)
        for index, row in enumerate(rows):
            # Arbitrary index is only a world input; it is not elapsed real time.
            item = worlds.Item(row.item, row.skill, "unknown", difficulty=0.5)
            observation, _ = world.step(worlds.Action(item, index, str(index)))
            generated.append(
                forget_se.Event(
                    index + 2, learner, observation.item, observation.skill, index, int(observation.first_correct)
                )
            )
    return generated


def run(path, seed=4, family="continuous"):
    events = forget_se.load(path)
    groups = {name: [] for name in ("train", "development", "test")}
    for event in events:
        groups[split(event.learner)].append(event)
    if not groups["train"] or not groups["test"]:
        raise ValueError("learner split requires at least one training and one test learner")
    count = len({e.learner for e in groups["test"]})
    synthetic = generate(groups["train"], count, seed, family)
    summaries = {name: summarize(rows) for name, rows in groups.items()}
    summaries["synthetic"] = summarize(synthetic)
    return {
        "status": "exploratory observation comparison; fidelity not established",
        "split": "replay.split SHA-256 learner split: 60% train, 20% development, 20% test",
        "seed": seed,
        "world_family": family,
        "world_version": worlds.VERSION,
        "sample_counts": {
            name: {
                "learners": summary["learners"],
                "events": summary["events"],
                "score_counts": summary["score_counts"],
            }
            for name, summary in summaries.items()
        },
        "comparisons_to_test": {
            "train": compare(summaries["test"], summaries["train"]),
            "synthetic": compare(summaries["test"], summaries["synthetic"]),
        },
        "limitations": [
            (
                "FORGET-SE log_id and source row order are not verified "
                "chronology; no temporal or sequential comparisons are m"
                "ade."
            ),
            (
                "No real timestamps or elapsed time are available; shuff"
                "led synthetic actions use an arbitrary index, not real "
                "time."
            ),
            (
                "Scores, first attempts, assistance, and question format"
                " have unverified semantics; partial scores are retained"
                " separately."
            ),
            (
                "Synthetic schedules resample training learner item-skil"
                "l bags; item difficulty, initial strengths, and world d"
                "ynamics are assumptions."
            ),
            (
                "Toy worlds produce binary first_correct observations; r"
                "eal binary scores are not verified as first independent"
                " responses."
            ),
            (
                "Held-out learners are observational, not independent ma"
                "stery truth or evidence of causal or policy validity."
            ),
            (
                "Distances are descriptive, with no acceptance threshold"
                " or uncertainty interval; matching marginals cannot est"
                "ablish fidelity."
            ),
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=4)
    parser.add_argument(
        "--family", choices=("continuous", "competency", "memorizer", "no_learning"), default="continuous"
    )
    args = parser.parse_args()
    result = run(args.forget_se, args.seed, args.family)
    report = json.dumps(result, indent=2, allow_nan=False) + "\n"
    Path(args.output).write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
