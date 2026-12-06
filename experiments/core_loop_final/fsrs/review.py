"""schedule_review(card, evidence, scheduler): the due date for a card's next review (D009 EXP A2).

Step 1 of the retention pipeline (engine/RETENTION_PIPELINE.md): the scheduler is a swappable part. `next_step` only
needs "when is this card due"; which brain answers is a `Scheduler`. The shipped one is the fixed ladder from T020
section 2.4: 1, 3, 7, 14, 30, 60, 120 days after the last assessed evidence. A passed review moves up a rung and any
failed assessed evidence drops back to the bottom. It beat SM-2 and FSRS-6 (defaults) once a spacing effect was
simulated (experiments/retention/REPORT.md repeats the check). Other schedulers (engine/fsrs.py) plug in the same
way and can run in shadow beside it (engine/review_log.py). Pure: order of `evidence` doesn't matter, no clock,
no store.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from experiments.core_loop_final.fsrs.types import CardDef, Evidence

LADDER_DAYS = (1, 3, 7, 14, 30, 60, 120)

# The bucket level (estimated chance of recall) is a power law: recall is 0.9 at one "stability" of elapsed time.
_DECAY = 0.5
_FACTOR = 0.9 ** (-1 / _DECAY) - 1


def power_recall(elapsed_days: float, stability_days: float) -> float:
    return (1 + _FACTOR * max(elapsed_days, 0.0) / max(stability_days, 1e-6)) ** -_DECAY


@dataclass(frozen=True)
class Review:
    """One assessed answer on a card, in time order. `grade` is the FSRS-style 1 to 4 (see `grade_of`)."""

    at: datetime
    passed: bool
    kind: str
    grade: int
    evidence_id: str


def grade_of(e: Evidence) -> int:
    """1 Again (failed), 2 Hard (passed, medium strength), 3 Good (passed, strong). 4 Easy is never produced: nothing in
    the evidence says "too easy". tech-pm decides whether to collect it (T028)."""
    if not e.passed:
        return 1
    return 3 if e.strength == "strong" else 2


def assessed_history(card: CardDef, evidence: Iterable[Evidence]) -> list[Review]:
    """The card's assessed answers (no claims, no weak evidence), oldest first. The first one is the proof."""
    ev = sorted((e for e in evidence if e.leaf in card.leaves and e.kind != "claim" and e.strength != "weak"),
                key=lambda e: (e.at, e.id))
    return [Review(e.at, e.passed, e.kind, grade_of(e), e.id) for e in ev]


class Scheduler(Protocol):
    name: str

    def due(self, history: Sequence[Review]) -> datetime | None:
        """When the next review falls due, or None when there is no assessed history."""

    def level(self, history: Sequence[Review], now: datetime) -> float | None:
        """Estimated chance the student recalls the card at `now` (the bucket level), or None without history."""


class LadderScheduler:
    name = "ladder"

    def rung(self, history: Sequence[Review]) -> int:
        """Which step of the ladder the card is on (0 = the 1-day step)."""
        return self._rung(history)

    def _rung(self, history: Sequence[Review]) -> int:
        rung = 0
        for r in history:
            if not r.passed:
                rung = 0
            elif r.kind == "review":
                rung += 1
        return min(rung, len(LADDER_DAYS) - 1)

    def due(self, history: Sequence[Review]) -> datetime | None:
        if not history:
            return None
        return history[-1].at + timedelta(days=LADDER_DAYS[self._rung(history)])

    def level(self, history: Sequence[Review], now: datetime) -> float | None:
        """The rung's interval stands in for stability, so the level is 0.9 on the due date and falls from there."""
        if not history:
            return None
        return power_recall((now - history[-1].at).total_seconds() / 86400, LADDER_DAYS[self._rung(history)])


LADDER = LadderScheduler()


def schedule_review(card: CardDef, evidence: Iterable[Evidence], scheduler: Scheduler = LADDER) -> datetime | None:
    """Due date of the next review, or None when the card has no assessed evidence yet."""
    return scheduler.due(assessed_history(card, evidence))


def retention_level(card: CardDef, evidence: Iterable[Evidence], now: datetime,
                    scheduler: Scheduler = LADDER) -> float | None:
    """The bucket level to show ("fresh" or "fading"), or None when the card has no assessed evidence."""
    return scheduler.level(assessed_history(card, evidence), now)
