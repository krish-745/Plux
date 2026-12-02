"""Step 4 of the retention pipeline: per-student adjustment and graph features, on top of the pooled FSRS weights.

Both pieces only scale the stability of a card (FsrsScheduler.scale and .topic_mult), so the pooled model stays the
base and nothing here can break its schedule shape.

* `student_scale`: one number per student, learned from that student's own answers with a pull toward 1 (the pooled
  average). With few answers it stays near 1; with many it moves. The pull is a Gaussian prior on log(scale).
* `TopicCoeffs`: how much a topic's graph features (difficulty, faded prerequisites) change its stability. The
  default is all zeros, which switches it off. `fit_topic_coeffs` learns them offline from pooled answers; use them
  only if a held-out check (as in `fsrs.adopt_if_better`) says they help.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from engine.fsrs import FsrsScheduler, log_loss
from engine.review import Review

SCALE_GRID = tuple(0.25 * 1.15 ** i for i in range(21))  # 0.25 .. about 4


@dataclass(frozen=True)
class TopicCoeffs:
    """log stability multiplier = difficulty * `difficulty` + prereq_fading * `prereq_fading` (features in 0..1)."""

    difficulty: float = 0.0
    prereq_fading: float = 0.0

    def multiplier(self, difficulty: float, prereq_fading: float) -> float:
        return math.exp(self.difficulty * difficulty + self.prereq_fading * prereq_fading)


def student_scale(histories: Sequence[Sequence[Review]], weights: Sequence[float], prior_sd: float = 0.4) -> float:
    """This student's stability scale. `histories` are the student's cards. Returns 1.0 with no usable answers."""
    if sum(len(h) - 1 for h in histories if len(h) > 1) <= 0:
        return 1.0
    n = sum(len(h) - 1 for h in histories if len(h) > 1)

    def cost(k):
        return log_loss(histories, lambda: FsrsScheduler(weights, scale=k)) * n + math.log(k) ** 2 / (2 * prior_sd ** 2)

    return min(SCALE_GRID, key=cost)


def fit_topic_coeffs(items: Sequence[tuple[float, float, Sequence[Review]]], weights: Sequence[float],
                     grid: Sequence[float] = (-1.0, -0.5, 0.0, 0.5, 1.0), prior_sd: float = 1.0) -> TopicCoeffs:
    """`items` = (difficulty, prereq_fading, history) per card. Coordinate search over the two coefficients, with a
    Gaussian prior (sd `prior_sd`) on each, counted in total nats so that more answers loosen the pull toward zero."""
    n_answers = sum(len(h) - 1 for _, _, h in items if len(h) > 1) or 1

    def obj(c: TopicCoeffs):
        tot = n = 0.0
        for diff, fade, h in items:
            if len(h) < 2:
                continue
            m = c.multiplier(diff, fade)
            ll = log_loss([h], lambda m=m: FsrsScheduler(weights, topic_mult=m))
            k = len(h) - 1
            tot, n = tot + ll * k, n + k
        return (tot / n if n else 0.0) + (c.difficulty ** 2 + c.prereq_fading ** 2) / (2 * prior_sd ** 2 * n_answers)

    best, c = obj(TopicCoeffs()), TopicCoeffs()
    for _ in range(2):
        for field in ("difficulty", "prereq_fading"):
            for g in grid:
                cand = TopicCoeffs(**{**c.__dict__, field: g})
                if (o := obj(cand)) < best - 1e-9:
                    best, c = o, cand
    return c
