"""Calibrate frozen item snapshots from an independent background population."""

import math
import random
from dataclasses import dataclass

from ..item_calibration import fit
from .environment import Environment

MILESTONES = (0, 8, 24, 64, 160, 320)


@dataclass(frozen=True)
class Snapshot:
    version: str
    background_learners: int
    difficulties: dict
    counts: dict
    source_events: int


def generate(seed, family, base_rate, milestones=MILESTONES, include_events=False):
    if not milestones or milestones[0] != 0 or tuple(sorted(set(milestones))) != tuple(milestones):
        raise ValueError("milestones must start at zero and be distinct and increasing")
    world = Environment(seed, family, base_rate=base_rate)
    items = world.practice_items()
    events, snapshots, quality = [], [], []
    true_b = world.evaluator_difficulties()
    for milestone in milestones:
        while len({x[0] for x in events}) < milestone:
            learner = f"background-{len({x[0] for x in events})}"
            world.initial(learner)
            rng = random.Random(f"{seed}:{family}:{learner}:exposure")
            for i, item in enumerate(rng.sample(items, 6)):
                obs = world.response(learner, item, i, practice=False)
                events.append((learner, item, obs.correct))
        if events:
            fitted = fit(events, version=f"{family}-{seed}-{milestone}", max_iter=100, tolerance=1e-6)
            if not fitted.converged:
                raise RuntimeError(f"item calibration did not converge for {family}, {milestone}")
            estimates, counts = fitted.difficulty, fitted.counts
        else:
            estimates, counts = {}, {}
        difficulties = {item: estimates.get(item, 0.0) for item in items}
        count_by_item = {item: counts.get(item, 0) for item in items}
        snap = Snapshot(f"{family}-{seed}-{milestone}", milestone, difficulties, count_by_item, len(events))
        snapshots.append(snap)
        # Centering permits comparison of relative item ordering on an anchored scale.
        true_center = sum(true_b.values()) / len(items)
        estimated_center = sum(difficulties.values()) / len(items)
        rmse = math.sqrt(
            sum(((difficulties[item] - estimated_center) - (true_b[item] - true_center)) ** 2 for item in items)
            / len(items)
        )
        quality.append(
            {
                "version": snap.version,
                "background_learners": milestone,
                "events": len(events),
                "mean_item_exposures": len(events) / len(items),
                "relative_difficulty_rmse": rmse,
                "background_score_one_rate": sum(y for _, _, y in events) / len(events) if events else None,
                "counts_min": min(count_by_item.values()),
                "counts_max": max(count_by_item.values()),
            }
        )
    if include_events:
        return snapshots, quality, events
    return snapshots, quality
