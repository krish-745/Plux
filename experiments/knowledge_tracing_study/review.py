"""Offline review-policy controls; these are not changes to the live scheduler."""

from dataclasses import dataclass
from math import log


@dataclass
class Ladder:
    """Fixed review rungs; interval values are experiment parameters in days."""

    intervals: tuple = (1.0, 3.0, 7.0, 14.0, 30.0)
    rung: int = 0

    def observe(self, correct: bool, now: float):
        self.rung = min(len(self.intervals) - 1, self.rung + 1) if correct else max(0, self.rung - 1)
        return now + self.intervals[self.rung]


@dataclass
class Leitner:
    intervals: tuple = (1.0, 2.0, 4.0, 8.0, 16.0)
    box: int = 0

    def observe(self, correct: bool, now: float):
        self.box = min(len(self.intervals) - 1, self.box + 1) if correct else 0
        return now + self.intervals[self.box]


@dataclass
class SM2:
    """Binary success/failure adaptation, not a full six-grade SM-2 implementation."""

    ease: float = 2.5
    successes: int = 0
    interval: float = 0.0

    def observe(self, correct: bool, now: float):
        if not correct:
            self.successes, self.interval = 0, 1.0
            self.ease = max(1.3, self.ease - 0.2)
        else:
            self.successes += 1
            self.interval = 1.0 if self.successes == 1 else 6.0 if self.successes == 2 else self.interval * self.ease
        return now + self.interval


def half_life_recall(elapsed_days: float, half_life_days: float):
    if elapsed_days < 0 or half_life_days <= 0:
        raise ValueError("invalid gap or half-life")
    return 2 ** (-elapsed_days / half_life_days)


def half_life_due(now: float, half_life_days: float, target: float = 0.8):
    if half_life_days <= 0 or not 0 < target < 1:
        raise ValueError("invalid half-life or target")
    return now - half_life_days * log(target) / log(2)
