"""Spaced review: one FSRS-6 card per (learner, skill) and the two-strike retention rule for proven skills.

FSRS maths is the repo's `engine/fsrs.py` (FSRS-6, present on the unified backend branch unchanged), so the card is
just its graded history. As experiments/core_loop/reviews.py and prototype_2/memory.py: the card starts at the
skill's first answer (practice included); the first answer on each later calendar day is a review graded
Again (wrong), Hard (right with a hint or slow) or Good. Later answers that day change ability only.

Two strikes: a proven skill that fails a due review goes at_risk and gets one fresh confirm question; a pass
brings it back to retained, a fail lapses it (back to practising, mastery score restarted). The card is kept.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from experiments.core_loop_final.fsrs.fsrs import DEFAULT_WEIGHTS, FsrsScheduler
from experiments.core_loop_final.fsrs.review import Review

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

    def reviews(self) -> list[Review]:
        return [Review(datetime.fromisoformat(a), g >= 2, "answer", g, f"r{i}")
                for i, (a, g) in enumerate(self.history)]

    def is_review(self, at: datetime) -> bool:
        """True when this answer counts for the card: the first ever, or the first on a later day than the last."""
        return not self.history or datetime.fromisoformat(self.history[-1][0]).date() != at.date()

    def observe(self, at: datetime, correct: bool, hinted_or_slow: bool) -> int | None:
        if not self.is_review(at):
            return None
        g = grade(correct, hinted_or_slow)
        self.history.append((at.isoformat(), g))
        return g

    def due_at(self, weights: Sequence[float] = DEFAULT_WEIGHTS, retention: float = 0.90) -> datetime | None:
        return FsrsScheduler(weights, retention=retention).due(self.reviews()) if self.started else None

    def recall(self, now: datetime, weights: Sequence[float] = DEFAULT_WEIGHTS) -> float | None:
        return FsrsScheduler(weights).level(self.reviews(), now) if self.started else None


def on_review(status: str, correct: bool) -> str:
    """retained -> at_risk on a failed due review."""
    return "at_risk" if status == "retained" and not correct else status


def on_review_confirm(status: str, correct: bool) -> str:
    """at_risk -> retained (pass) or lapsed (fail)."""
    if status != "at_risk":
        return status
    return "retained" if correct else "lapsed"
