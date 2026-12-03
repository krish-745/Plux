"""FSRS-6 memory per (student, skill), step by step (ARCHITECTURE.md 5.5).

The formulas are engine/fsrs.py's FsrsScheduler.replay, applied one review at a time so the state can live in a table
row; tests/test_memory.py checks the two agree. The weights come from the active row of p2_fsrs_params (stock FSRS-6
defaults until the tuner adopts a fit). Pure functions.

* The card starts at the skill's first assessed answer.
* The first answer each (UTC) day is a review; later answers that day change ability only.
* Recall R(t) = (1 + factor * t / S) ** -w20, the FSRS-6 curve with its learned decay.
* Forgetting feeds the ability state only as uncertainty: var_eff = var + kappa * (1 - R), worked out when read.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from prototype.api.engine2.config import Config

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
DEFAULT_WEIGHTS = (0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835,
                   0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542)


@dataclass(frozen=True)
class MemoryState:
    s: float  # stability, days
    d: float  # difficulty, 1 to 10
    last_review_at: datetime


class Fsrs:
    """`scale` stretches stability for one student (fitted by the tuner; 1.0 until then)."""

    def __init__(self, weights: Sequence[float], scale: float = 1.0):
        if len(weights) != 21:
            raise ValueError(f"FSRS-6 needs 21 weights, got {len(weights)}")
        self.w = tuple(float(x) for x in weights)
        self.scale = scale
        self.decay = -self.w[20]
        self.factor = 0.9 ** (1 / self.decay) - 1

    def _d0(self, g: int) -> float:
        return min(10.0, max(1.0, self.w[4] - math.exp(self.w[5] * (g - 1)) + 1))

    def recall(self, s: float, days: float) -> float:
        return (1 + self.factor * max(days, 0.0) / (s * self.scale)) ** self.decay

    def recall_at(self, m: MemoryState | None, now: datetime) -> float:
        """1.0 before the card exists: nothing learned yet, so nothing forgotten."""
        if m is None:
            return 1.0
        return self.recall(m.s, (now - m.last_review_at).total_seconds() / 86400)

    def start(self, grade: int, at: datetime) -> MemoryState:
        return MemoryState(max(0.01, self.w[grade - 1]), self._d0(grade), at)

    def review(self, m: MemoryState, grade: int, at: datetime) -> MemoryState:
        w, s, d = self.w, m.s, m.d
        rec = self.recall_at(m, at)
        if grade >= HARD:
            hard = w[15] if grade == HARD else 1.0
            easy = w[16] if grade == EASY else 1.0
            s = s * (1 + math.exp(w[8]) * (11 - d) * s ** (-w[9]) * (math.exp((1 - rec) * w[10]) - 1) * hard * easy)
        else:
            lapse = w[11] * d ** (-w[12]) * ((s + 1) ** w[13] - 1) * math.exp((1 - rec) * w[14])
            s = min(lapse, s / math.exp(w[17] * w[18]))
        d = d + (-w[6] * (grade - 3)) * (10 - d) / 9
        d = min(10.0, max(1.0, w[7] * self._d0(EASY) + (1 - w[7]) * d))
        return MemoryState(max(0.01, s), d, at)

    def interval_days(self, m: MemoryState, retention: float) -> int:
        days = self.scale * m.s / self.factor * (retention ** (1 / self.decay) - 1)
        return max(1, round(days))

    def due_at(self, m: MemoryState, retention: float) -> datetime:
        return m.last_review_at + timedelta(days=self.interval_days(m, retention))


def is_review(m: MemoryState | None, at: datetime) -> bool:
    """A new card, or the first answer on a later UTC day than the last review."""
    return m is None or at.date() != m.last_review_at.date()


def grade(passed: bool, hinted_or_slow: bool, fast: bool, b: float, theta: float) -> int:
    """Wrong: Again. Right with hints or slow: Hard. Right, fast, on a question harder than the ability: Easy.
    Otherwise right: Good."""
    if not passed:
        return AGAIN
    if hinted_or_slow:
        return HARD
    if fast and b > theta:
        return EASY
    return GOOD


def var_eff(var: float, recall: float, cfg: Config) -> float:
    return min(cfg.var_max, var + cfg.forget_kappa * (1.0 - recall))
