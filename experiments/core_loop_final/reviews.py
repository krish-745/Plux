"""Spaced review: one FSRS-7 card per (learner, skill) and the two-strike retention rule for proven skills.

FSRS maths is `fsrs7.py` (the official FSRS-7; FSRS-6 is gone from the core loop, FSRS7_REPORT.md says why), so the
card is just its graded history. Every graded answer is one event, same-day answers included: FSRS-7 counts time in
fractional days, and feeding it same-day answers predicted later-day reviews better in every test (FSRS7_REPORT.md).
Grades: Again (wrong), Hard (right with a hint or slow) or Good. Reviews are still only due on a later day.

Two strikes: a proven skill that fails a due review goes at_risk and gets one fresh confirm question; a pass
brings it back to retained, a fail lapses it (back to practising, mastery score restarted). The card is kept.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from .fsrs7 import DEFAULT_WEIGHTS, Fsrs7

AGAIN, HARD, GOOD = 1, 2, 3


def grade(correct: bool, hinted_or_slow: bool) -> int:
    if not correct:
        return AGAIN
    return HARD if hinted_or_slow else GOOD


class Card:
    """history: list of (iso time, grade); JSON-safe so it lives in the skill-state row."""

    def __init__(self, history: Sequence[Sequence] | None = None):
        self.history: list[tuple[str, int]] = [(str(a), int(g)) for a, g in (history or [])]

    @property
    def started(self) -> bool:
        return bool(self.history)

    def timed(self) -> list[tuple[datetime, int]]:
        return [(datetime.fromisoformat(a), g) for a, g in self.history]

    def is_new_day(self, at: datetime) -> bool:
        """True for the first answer ever or the first on a later calendar day (what a review is scored on)."""
        return not self.history or datetime.fromisoformat(self.history[-1][0]).date() != at.date()

    def observe(self, at: datetime, correct: bool, hinted_or_slow: bool) -> int:
        """Every answer is graded and kept, same-day ones too."""
        g = grade(correct, hinted_or_slow)
        self.history.append((at.isoformat(), g))
        return g

    def due_at(self, weights: Sequence[float] = DEFAULT_WEIGHTS, retention: float = 0.90) -> datetime | None:
        return Fsrs7(weights, retention).due(self.timed()) if self.started else None

    def recall(self, now: datetime, weights: Sequence[float] = DEFAULT_WEIGHTS) -> float | None:
        return Fsrs7(weights).recall(self.timed(), now) if self.started else None


def on_review(status: str, correct: bool) -> str:
    """retained -> at_risk on a failed due review."""
    return "at_risk" if status == "retained" and not correct else status


def on_review_confirm(status: str, correct: bool) -> str:
    """at_risk -> retained (pass) or lapsed (fail)."""
    if status != "at_risk":
        return status
    return "retained" if correct else "lapsed"
