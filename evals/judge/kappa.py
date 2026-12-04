"""Unweighted Cohen's kappa for categorical labels."""
from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence


def cohen_kappa(human: Sequence[Hashable], model: Sequence[Hashable]) -> float | None:
    """Return None when there are no pairs or expected agreement is 1 (undefined)."""
    n = len(human)
    if n != len(model):
        raise ValueError("human and model label counts differ")
    if n == 0:
        return None

    human_counts = Counter(human)
    model_counts = Counter(model)
    agreements = sum(a == b for a, b in zip(human, model))
    # Scale both probabilities by n² to keep the threshold comparison precise.
    expected = sum(count * model_counts[label] for label, count in human_counts.items())
    denominator = n * n - expected
    return (agreements * n - expected) / denominator if denominator else None
