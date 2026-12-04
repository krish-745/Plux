"""Common research event contract; absent evidence stays unknown, never inferred."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Event:
    source: str
    event_id: str
    learner_id: str
    item_id: str
    skill_ids: tuple[str, ...]
    score: Decimal | None
    correctness: int | None
    timestamp: str | None = None
    source_order: int | None = None
    attempt: int | None = None
    hints: int | None = None
    duration_ms: int | None = None
    item_format: str | None = None
    first_independent: bool | None = None
    proof_eligible: bool = False
    review_eligible: bool = False

    def __post_init__(self):
        if not all((self.source, self.event_id, self.learner_id, self.item_id)):
            raise ValueError("source, event, learner and item IDs required")
        if self.correctness not in (None, 0, 1):
            raise ValueError("correctness must be binary or unknown")
        if self.score is not None and (not self.score.is_finite() or not 0 <= self.score <= 1):
            raise ValueError("score must be in [0,1]")
        if self.attempt is not None and self.attempt < 1:
            raise ValueError("attempt must be positive or unknown")
        if self.hints is not None and self.hints < 0:
            raise ValueError("hints must be nonnegative or unknown")
        if self.duration_ms is not None and self.duration_ms < 0:
            raise ValueError("duration must be nonnegative or unknown")
        if self.proof_eligible and self.first_independent is not True:
            raise ValueError("proof requires established independent first response")


def from_forget(event):
    return Event(
        "forget-se",
        f"forget-se:row:{event.source_row}",
        f"forget-se:learner:{event.learner}",
        f"forget-se:item:{event.item}",
        (f"forget-se:skill:{event.skill}",),
        event.score,
        event.binary_outcome,
        source_order=event.source_order_token,
    )


def from_archive(event):
    if not event.learner or not event.item:
        raise ValueError("cannot normalize event without learner and item")
    return Event(
        event.source,
        event.event_id or f"{event.source}:{event.member}:{event.source_row}",
        event.learner,
        event.item,
        event.skills,
        event.score,
        event.outcome,
        timestamp=event.timestamp,
        attempt=event.attempt if event.attempt else None,
        hints=event.hints,
        duration_ms=event.duration_ms,
        item_format=event.item_type,
        first_independent=None,
        proof_eligible=False,
        review_eligible=False,
    )
