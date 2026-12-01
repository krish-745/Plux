"""The five review-timing policies specified in experiments/t046/SPEC.md."""

from __future__ import annotations

from typing import Protocol

from experiments.t046.memory import AGAIN, FSRS_RETENTION, GOOD, Fsrs6, FsrsState

LADDER_DAYS: tuple[int, ...] = (1, 3, 7, 14, 30, 60, 120)
MAX_RUNG = len(LADDER_DAYS) - 1

ARM_NAMES: tuple[str, ...] = (
    "ladder",
    "fsrs_default",
    "fsrs_fitted",
    "guarded_mix",
    "one_rung_limit",
)


def guarded_interval(rung: int, fsrs_interval: int, max_extend: int) -> int:
    """Clip fitted FSRS interval to [L[max(0, k-1)], L[min(6, k+max_extend)]]."""
    lo = LADDER_DAYS[max(0, rung - 1)]
    hi = LADDER_DAYS[min(MAX_RUNG, rung + max_extend)]
    if fsrs_interval < lo:
        return lo
    if fsrs_interval > hi:
        return hi
    return fsrs_interval


class CardPolicy(Protocol):
    """Per-card stateful timing policy receiving only (day, passed)."""

    def start(self, day: int) -> int:
        """Initialize on first successful assessment at `day`; return first due day."""

    def review(self, day: int, passed: bool) -> int:
        """Record an observed review on `day`; return next due day."""


class LadderPolicy:
    """Fixed ladder (engine/review.py): 1, 3, 7, 14, 30, 60, 120 days."""

    def __init__(self) -> None:
        self.rung = 0

    def start(self, day: int) -> int:
        self.rung = 0
        return day + LADDER_DAYS[0]

    def review(self, day: int, passed: bool) -> int:
        if passed:
            self.rung = min(MAX_RUNG, self.rung + 1)
        else:
            self.rung = 0
        return day + LADDER_DAYS[self.rung]


class FsrsPolicy:
    """FSRS-6 with target recall 0.90 and optional personal stability scale."""

    def __init__(self, scale: float = 1.0) -> None:
        self.fsrs = Fsrs6(retention=FSRS_RETENTION, scale=scale)
        self.state: FsrsState | None = None

    def start(self, day: int) -> int:
        self.state = self.fsrs.start(GOOD, day)
        return self.fsrs.due_day(self.state)

    def review(self, day: int, passed: bool) -> int:
        assert self.state is not None
        self.state = self.fsrs.review(self.state, GOOD if passed else AGAIN, day)
        return self.fsrs.due_day(self.state)


class GuardedMixPolicy:
    """Ladder rung + fitted FSRS clipped to [L[max(0,k-1)], L[min(6,k+max_extend)]].

    At initialization or after any failure, schedules exactly +1 day.
    Moving a date never earns another rung.
    """

    def __init__(self, fitted_scale: float, max_extend: int) -> None:
        self.fsrs = Fsrs6(retention=FSRS_RETENTION, scale=fitted_scale)
        self.max_extend = max_extend
        self.rung = 0
        self.state: FsrsState | None = None

    def start(self, day: int) -> int:
        self.rung = 0
        self.state = self.fsrs.start(GOOD, day)
        return day + 1

    def review(self, day: int, passed: bool) -> int:
        assert self.state is not None
        self.state = self.fsrs.review(self.state, GOOD if passed else AGAIN, day)
        if not passed:
            self.rung = 0
            return day + 1
        self.rung = min(MAX_RUNG, self.rung + 1)
        f_int = self.fsrs.interval_days(self.state)
        return day + guarded_interval(self.rung, f_int, self.max_extend)


def make_policy(arm_name: str, fitted_scale: float = 1.0) -> CardPolicy:
    if arm_name == "ladder":
        return LadderPolicy()
    if arm_name == "fsrs_default":
        return FsrsPolicy(scale=1.0)
    if arm_name == "fsrs_fitted":
        return FsrsPolicy(scale=fitted_scale)
    if arm_name == "guarded_mix":
        return GuardedMixPolicy(fitted_scale=fitted_scale, max_extend=2)
    if arm_name == "one_rung_limit":
        return GuardedMixPolicy(fitted_scale=fitted_scale, max_extend=1)
    raise ValueError(f"Unknown arm: {arm_name}")
