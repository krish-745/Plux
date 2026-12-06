"""Seed difficulty and guessing floors."""

from __future__ import annotations

from .contracts import ProofItem

DEFAULT_SLOPE = 0.35


def b_seed(difficulty: float, slope: float = DEFAULT_SLOPE) -> float:
    """Seed item difficulty on the logit scale: slope * (difficulty - 5.5)."""
    return slope * (difficulty - 5.5)


def guess_floor(item: ProofItem) -> float:
    """Chance of a correct answer by guessing.

    mcq: 1 / n_options (default 4 options when unknown).
    msq: 1 / (2**n_options - 1) (every non-empty answer set is equally likely),
         or 0.05 when n_options is unknown.
    numeric: 0.0.
    """
    if item.fmt == "mcq":
        n = item.n_options if item.n_options else 4
        return 1.0 / n
    if item.fmt == "msq":
        if item.n_options:
            return 1.0 / (2**item.n_options - 1)
        return 0.05
    return 0.0
