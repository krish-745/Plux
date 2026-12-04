"""Training-learner block-resampling sensitivity control, not a causal simulator.

Only aggregate diagnostics may be persisted. Source learner IDs and raw bags
remain in memory. Sampling observed bags is an observed-data bootstrap, not a
new independent mechanism or a source of counterfactual answers.
"""

import random
from collections import defaultdict
from decimal import Decimal

from . import empirical_world, fidelity, forget_se


def run(path, seeds=(11, 12, 13)):
    groups = defaultdict(list)
    for event in forget_se.load(path):
        groups[empirical_world.split(event.learner)].append(event)
    if any(not groups[k] for k in ("train", "development", "test")):
        raise ValueError("three disjoint learner groups are required")
    blocks = defaultdict(list)
    for event in groups["train"]:
        blocks[event.learner].append(event)
    templates = [blocks[key] for key in sorted(blocks)]
    count = len({e.learner for e in groups["test"]})
    heldout = fidelity.summarize(groups["test"])
    results = []
    for seed in seeds:
        rng = random.Random(seed)
        rows = []
        for i in range(count):
            for e in rng.choice(templates):
                rows.append(forget_se.Event(0, f"resampled-{i}", e.item, e.skill, 0, Decimal(e.score)))
        comparison = fidelity.compare(heldout, fidelity.summarize(rows))
        results.append({"seed": seed, "events": len(rows), "distance": comparison})
    return {
        "kind": "training-learner block bootstrap",
        "test_learners": count,
        "replicates": results,
        "limitations": [
            "Observed training bags are resampled, not independent synthetic learner behavior.",
            "Unordered quiz bags cannot establish chronology, retention or intervention effects.",
            "Outputs are aggregate only; underlying learner bags must not be exported.",
            "The held-out test was previously inspected, so this is an exploratory sensitivity check.",
        ],
    }
