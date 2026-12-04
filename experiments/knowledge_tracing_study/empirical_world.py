"""Observational FORGET-SE generator, independent of candidate KT models.

Fit only on the study's training learner split. Exposure means the total count
of an item/skill pair in a learner's unordered bag, not prior practice. Neither
learning effects nor responses under interventions are identified by these data.
Generated events and reports must not be treated as anonymous real records.
"""

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from decimal import Decimal

from . import fidelity, forget_se


def split(learner, seed="funda-kt-1"):
    """Match the study learner partition without importing candidate models."""
    value = int.from_bytes(hashlib.sha256(f"{seed}:{learner}".encode()).digest()[:8], "big") % 100
    return "train" if value < 60 else "development" if value < 80 else "test"


def _groups(events):
    learners = defaultdict(list)
    for event in events:
        learners[event.learner].append(event)
    return learners


def _exposure_rows(events):
    for rows in _groups(events).values():
        counts = Counter((e.item, e.skill) for e in rows)
        for event in rows:
            yield event, counts[(event.item, event.skill)]


class EmpiricalWorld:
    """Distributional bag generator; retains fitted aggregates, never learner bags."""

    def __init__(self, events):
        events = list(events)
        if not events or any(split(e.learner) != "train" for e in events):
            raise ValueError("fit requires only nonempty training learner events")
        groups = _groups(events)
        self.lengths = tuple(sorted(len(rows) for rows in groups.values()))
        exposure = defaultdict(Counter)
        responses = defaultdict(Counter)
        pairs = Counter()
        for rows in groups.values():
            counts = Counter((e.item, e.skill) for e in rows)
            for pair, n in counts.items():
                pairs[pair] += 1
                exposure[pair][n] += 1
            for e in rows:
                responses[(e.item, e.skill, counts[(e.item, e.skill)])][e.score] += 1
        self.pairs = dict(pairs)
        self.exposure = {k: dict(v) for k, v in exposure.items()}
        self.responses = {k: dict(v) for k, v in responses.items()}

    @staticmethod
    def _draw(rng, weights):
        values = sorted(weights)
        return rng.choices(values, weights=[weights[v] for v in values], k=1)[0]

    def generate(self, count, seed=0):
        """Generate unordered bags with fresh IDs; no source rows or learner IDs."""
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("count must be a positive integer")
        rng = random.Random(seed)
        generated = []
        for learner in range(count):
            remaining = rng.choice(self.lengths)
            # Each pair appears at most once per bag, with its fitted total exposure.
            available = dict(self.pairs)
            while remaining and available:
                pair = self._draw(rng, available)
                del available[pair]
                possible = {n: w for n, w in self.exposure[pair].items() if n <= remaining}
                if not possible:
                    continue
                n = self._draw(rng, possible)
                distribution = self.responses[(*pair, n)]
                for _ in range(n):
                    score = self._draw(rng, distribution)
                    generated.append(forget_se.Event(0, f"synthetic-{learner}", *pair, 0, score))
                remaining -= n
        return generated


def _conditional(events):
    result = defaultdict(lambda: [0, Decimal(0)])
    for event, exposure in _exposure_rows(events):
        cell = result[(event.item, event.skill, exposure)]
        cell[0] += 1
        cell[1] += event.score
    return result


def diagnostics(reference, synthetic):
    """Aggregate held-out comparisons; no item, skill, or learner identifiers."""
    reference, synthetic = list(reference), list(synthetic)
    if not reference or not synthetic:
        raise ValueError("diagnostics require nonempty samples")
    a, b = _conditional(reference), _conditional(synthetic)
    common = a.keys() & b.keys()
    covered = sum(a[k][0] for k in common)
    error = (
        sum(a[k][0] * abs(float(a[k][1] / a[k][0] - b[k][1] / b[k][0])) for k in common) / covered if covered else None
    )

    def exposures(rows):
        return Counter(n for _, n in _exposure_rows(rows))

    ea, eb = exposures(reference), exposures(synthetic)
    exposure_tv = sum(abs(ea[k] / len(reference) - eb[k] / len(synthetic)) for k in ea.keys() | eb.keys()) / 2
    return {
        "observation_distances": fidelity.compare(fidelity.summarize(reference), fidelity.summarize(synthetic)),
        "exposure_total_variation": exposure_tv,
        "conditional_score_mean_absolute_error": error,
        "conditional_reference_events_covered": covered,
        "conditional_reference_events_total": len(reference),
        "conditional_shared_cells": len(common),
    }


def run(path, seed=4):
    groups = defaultdict(list)
    for event in forget_se.load(path):
        groups[split(event.learner)].append(event)
    if not groups["train"] or not groups["test"]:
        raise ValueError("training and held-out test learners required")
    world = EmpiricalWorld(groups["train"])
    synthetic = world.generate(len(_groups(groups["test"])), seed)
    return {
        "status": "exploratory descriptive fidelity; no threshold established",
        "split": "replay.split learner hash; fit exclusively on train; test held out",
        "seed": seed,
        "counts": {
            name: {"learners": len(_groups(rows)), "events": len(rows)}
            for name, rows in [("train", groups["train"]), ("test", groups["test"]), ("synthetic", synthetic)]
        },
        "test_vs_synthetic": diagnostics(groups["test"], synthetic),
        "test_vs_train": diagnostics(groups["test"], groups["train"]),
        "limitations": [
            "Exposure is total item-skill repetitions in an unordered learner bag, not prior exposure or time.",
            "Item and skill semantics, score meaning, chronology, and assistance are not verified.",
            (
                "Conditional associations and held-out fidelity do not i"
                "dentify causal learning, forgetting, or intervention ef"
                "fects."
            ),
            (
                "Synthetic bags sample pair exposures independently and "
                "do not reproduce learner-level dependence; sparse cells"
                " can be unstable."
            ),
            "Aggregate comparisons are descriptive, lack uncertainty intervals, and do not establish policy validity.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--seed", type=int, default=4)
    args = parser.parse_args()
    print(json.dumps(run(args.forget_se, args.seed), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
