"""Independent offline review controls, using caller-supplied observation times.

Times and intervals are finite numbers in days on the same caller-chosen clock.
The caller must obtain observation times and outcomes from actual records; this
module does not infer times or fit a model. HLR's half-life must be supplied
explicitly from a fit (or clearly identified by the caller as an assumption).
The 0.8 recall target and ladder rungs below are policy defaults, not fits.
These controls do not establish counterfactual learning or scheduler superiority.
"""

from dataclasses import dataclass
from math import isfinite

from experiments.knowledge_tracing_study.review import half_life_due


def _finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


@dataclass(frozen=True)
class HLR:
    """Schedule from an externally estimated half-life, in days.

    Supply a new estimate after each observed response if the fitted model is
    history-dependent. This class does not itself update or fit that estimate.
    """

    half_life_days: float
    target: float = 0.8

    def __post_init__(self):
        if not _finite(self.half_life_days) or self.half_life_days <= 0:
            raise ValueError("half-life must be positive and finite")
        if not _finite(self.target) or not 0 < self.target < 1:
            raise ValueError("target must be finite and between zero and one")

    def observe(self, correct: bool, now: float):
        if type(correct) is not bool or not _finite(now):
            raise ValueError("observation requires a binary outcome and finite time")
        return half_life_due(now, self.half_life_days, self.target)


@dataclass
class VariableLadder:
    """Fixed-rung control with guarded variable-length, increasing intervals.

    Default rung values match the historical D017 ladder, in days, but this
    experimental variant retreats one rung on failure; historical D017 resets
    to the first rung. These are policy choices, not fitted estimates.
    """

    intervals: tuple = (1.0, 3.0, 7.0, 14.0, 30.0, 60.0, 120.0)
    rung: int = 0

    def __post_init__(self):
        self.intervals = tuple(self.intervals)
        if (
            not self.intervals
            or any(not _finite(x) or x <= 0 for x in self.intervals)
            or any(a >= b for a, b in zip(self.intervals, self.intervals[1:], strict=False))
        ):
            raise ValueError("intervals must be positive, finite and strictly increasing")
        if type(self.rung) is not int or not 0 <= self.rung < len(self.intervals):
            raise ValueError("rung must index the intervals")

    def observe(self, correct: bool, now: float):
        if type(correct) is not bool or not _finite(now):
            raise ValueError("observation requires a binary outcome and finite time")
        self.rung = min(len(self.intervals) - 1, self.rung + 1) if correct else max(0, self.rung - 1)
        return now + self.intervals[self.rung]


@dataclass
class ResetLadder(VariableLadder):
    """Historical D017 rung values and reset-on-failure transition only."""

    def observe(self, correct: bool, now: float):
        if type(correct) is not bool or not _finite(now):
            raise ValueError("observation requires a binary outcome and finite time")
        self.rung = min(len(self.intervals) - 1, self.rung + 1) if correct else 0
        return now + self.intervals[self.rung]


@dataclass(frozen=True)
class DueReview:
    item: str
    due: float
    cost: float = 1.0


def allocate_due(reviews, now: float, budget: float):
    """Select due reviews in due order, spending at most the supplied budget.

    Equal due times preserve input order. A review too costly for the remaining
    budget is skipped, allowing later affordable reviews; future reviews are
    never selected. Costs and budget share caller-defined units. No item is
    removed or rescheduled, and duplicate item identifiers are rejected.
    """
    if not _finite(now) or not _finite(budget) or budget < 0:
        raise ValueError("time and nonnegative budget must be finite")
    reviews = list(reviews)
    seen = set()
    for review in reviews:
        if (
            not isinstance(review, DueReview)
            or not isinstance(review.item, str)
            or not review.item
            or not _finite(review.due)
            or not _finite(review.cost)
            or review.cost <= 0
        ):
            raise ValueError("invalid review")
        if review.item in seen:
            raise ValueError("duplicate review item")
        seen.add(review.item)
    chosen = []
    remaining = budget
    for review in sorted(reviews, key=lambda r: r.due):
        if review.due <= now and review.cost <= remaining:
            chosen.append(review)
            remaining -= review.cost
    return chosen
