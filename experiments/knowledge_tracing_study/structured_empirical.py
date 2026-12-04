"""Training-fitted, unordered synthetic learner bags and descriptive fidelity.

Difficulty strata are coarse observed score bands, not inferred mastery. Pair
co-occurrence is sampled conditionally within a stratum; no order, learning,
causal effect, or intervention response is implied. The fitted model contains
aggregate counts, which are not a privacy guarantee. Do not export source rows.
"""

import argparse
import json
import random
from collections import Counter, defaultdict

from . import empirical_world, forget_se


def _band(rows):
    mean = sum(float(e.score) for e in rows) / len(rows)
    return min(2, int(mean * 3))


class StructuredEmpirical:
    """Fit aggregate score strata, exposure counts, and pair co-occurrence."""

    def __init__(self, events):
        events = list(events)
        if not events or any(empirical_world.split(e.learner) != "train" for e in events):
            raise ValueError("fit requires only nonempty training learner events")
        groups = empirical_world._groups(events)
        strata = defaultdict(
            lambda: {
                "learners": 0,
                "lengths": Counter(),
                "pairs": Counter(),
                "exposures": defaultdict(Counter),
                "joint": defaultdict(Counter),
                "scores": defaultdict(Counter),
            }
        )
        for rows in groups.values():
            data = strata[_band(rows)]
            data["learners"] += 1
            data["lengths"][len(rows)] += 1
            counts = Counter((e.item, e.skill) for e in rows)
            for pair, n in counts.items():
                data["pairs"][pair] += 1
                data["exposures"][pair][n] += 1
                for other in counts:
                    if other != pair:
                        data["joint"][pair][other] += 1
            for e in rows:
                pair = (e.item, e.skill)
                data["scores"][(pair, counts[pair])][e.score] += 1
        self.strata = dict(strata)

    def generate(self, count, seed=0):
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("count must be a positive integer")
        rng = random.Random(seed)
        draw = empirical_world.EmpiricalWorld._draw
        result = []
        for learner in range(count):
            band = draw(rng, {k: v["learners"] for k, v in self.strata.items()})
            data = self.strata[band]
            remaining = draw(rng, data["lengths"])
            selected = []
            available = set(data["pairs"])
            while remaining and available:
                eligible = {p: {n: w for n, w in data["exposures"][p].items() if n <= remaining} for p in available}
                eligible = {p: counts for p, counts in eligible.items() if counts}
                if not eligible:
                    break
                # Base prevalence plus smoothed evidence from every selected pair.
                weights = {}
                for pair in eligible:
                    weight = data["pairs"][pair] / data["learners"]
                    for previous in selected:
                        weight *= (data["joint"][previous].get(pair, 0) + 1) / (data["pairs"][previous] + 2)
                    weights[pair] = weight
                pair = draw(rng, weights)
                available.remove(pair)
                selected.append(pair)
                n = draw(rng, eligible[pair])
                for _ in range(n):
                    score = draw(rng, data["scores"][(pair, n)])
                    result.append(forget_se.Event(0, f"synthetic-{learner}", *pair, 0, score))
                remaining -= n
        return result


def _joint_counts(events):
    groups = empirical_world._groups(events)
    pairs, joint = Counter(), Counter()
    for rows in groups.values():
        present = sorted({(e.item, e.skill) for e in rows})
        pairs.update(present)
        for i, pair in enumerate(present):
            for other in present[i + 1 :]:
                joint[(pair, other)] += 1
    return len(groups), pairs, joint


def diagnostics(reference, synthetic):
    """Aggregate-only comparisons, including pair prevalence and co-occurrence."""
    reference, synthetic = list(reference), list(synthetic)
    result = empirical_world.diagnostics(reference, synthetic)
    nr, pr, jr = _joint_counts(reference)
    ns, ps, js = _joint_counts(synthetic)
    # Average absolute prevalence difference, with coverage reported explicitly.
    for name, a, b in [("pair", pr, ps), ("pair_cooccurrence", jr, js)]:
        keys = a.keys() | b.keys()
        result[name + "_prevalence_mae"] = sum(abs(a[k] / nr - b[k] / ns) for k in keys) / len(keys) if keys else None
        result[name + "_reference_cells"] = len(a)
        result[name + "_shared_cells"] = len(a.keys() & b.keys())
    return result


def evaluate(events, seed=4):
    """Fit train only; report train, development, and test against synthetic."""
    groups = {name: [] for name in ("train", "development", "test")}
    for event in events:
        groups[empirical_world.split(event.learner)].append(event)
    if any(not rows for rows in groups.values()):
        raise ValueError("nonempty train, development, and test learner splits required")
    model = StructuredEmpirical(groups["train"])
    comparisons, counts = {}, {}
    for offset, (name, rows) in enumerate(groups.items()):
        n = len(empirical_world._groups(rows))
        synthetic = model.generate(n, seed + offset)
        comparisons[name] = diagnostics(rows, synthetic)
        counts[name] = {
            "learners": n,
            "events": len(rows),
            "synthetic_learners": len(empirical_world._groups(synthetic)),
            "synthetic_events": len(synthetic),
        }
    return {
        "status": "exploratory descriptive fidelity; no acceptance threshold",
        "split": "learner hash: fit train only; development and test compared separately",
        "seed": seed,
        "counts": counts,
        "comparisons": comparisons,
        "limitations": [
            "Difficulty strata describe observed score bands, not latent mastery or causal difficulty.",
            "Exposure is total repetitions in an unordered bag; pair dependence is an approximation.",
            "Sparse aggregates and synthetic outputs can disclose information; no privacy guarantee is made.",
            (
                "Source score semantics and chronology are unverified; f"
                "idelity does not establish causal learning or policy va"
                "lidity."
            ),
            "Descriptive distances have no uncertainty intervals or established thresholds.",
        ],
    }


def run(path, seed=4):
    return evaluate(forget_se.load(path), seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--seed", type=int, default=4)
    args = parser.parse_args()
    print(json.dumps(run(args.forget_se, args.seed), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
