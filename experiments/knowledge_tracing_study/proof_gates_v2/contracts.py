"""Data contracts for proof items and responses."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProofItem:
    """One proof item. ``difficulty`` is nominally 1..10 but may be a float
    (e.g. 5.5 gives a neutral b_seed of 0 for feasibility sweeps)."""

    item_id: str
    family: str
    fmt: str  # 'numeric' | 'mcq' | 'msq'
    n_options: int | None
    difficulty: float


@dataclass(frozen=True)
class ProofResponse:
    item: ProofItem
    correct: bool
    first_attempt: bool
    hinted: bool
    seen_before: bool


def eligible(r: ProofResponse) -> bool:
    """Only clean, first-attempt, unhinted, unseen responses count as evidence."""
    return r.first_attempt and not r.hinted and not r.seen_before
