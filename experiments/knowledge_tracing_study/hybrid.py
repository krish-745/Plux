"""Shadow prediction blending and evidence-gated handoff for offline experiments."""

import math
from dataclasses import dataclass


def blend(p_primary, p_secondary, weight):
    if not all(math.isfinite(v) and 0 <= v <= 1 for v in (p_primary, p_secondary, weight)):
        raise ValueError("probabilities and weight must be in [0,1]")
    return weight * p_primary + (1 - weight) * p_secondary


def fit_blend(validation_rows, candidates=tuple(i / 20 for i in range(21))):
    """Fit a weight only on supplied independent development predictions.

    Rows are (primary pre-answer prediction, secondary pre-answer prediction,
    observed binary response). A caller owns the disjoint learner split.
    """
    rows = tuple(validation_rows)
    candidates = tuple(candidates)
    if not rows or not candidates:
        raise ValueError("nonempty validation rows and candidate weights required")

    def loss(weight):
        total = 0.0
        for p, q, outcome in rows:
            if outcome not in (0, 1):
                raise ValueError("outcomes must be binary")
            total += (blend(p, q, weight) - outcome) ** 2
        return total / len(rows)

    return min(candidates, key=lambda weight: (loss(weight), weight))


@dataclass(frozen=True)
class ReadinessRule:
    """Experimental handoff rule; configure only from independent development data."""

    minimum_clean_calibrated: int
    maximum_variance: float
    minimum_fresh_calibrated: int

    def __post_init__(self):
        if (
            self.minimum_clean_calibrated < 0
            or self.minimum_fresh_calibrated < 0
            or not math.isfinite(self.maximum_variance)
            or self.maximum_variance <= 0
        ):
            raise ValueError("invalid readiness rule")

    def ready(self, clean_calibrated, variance, fresh_calibrated):
        if clean_calibrated < 0 or fresh_calibrated < 0 or not math.isfinite(variance) or variance < 0:
            raise ValueError("invalid readiness evidence")
        return (
            clean_calibrated >= self.minimum_clean_calibrated
            and fresh_calibrated >= self.minimum_fresh_calibrated
            and variance <= self.maximum_variance
        )


class Handoff:
    """Route using a frozen rule; both models always receive the same event once."""

    def __init__(self, starter, irt, rule):
        self.starter, self.irt, self.rule = starter, irt, rule
        self.clean_calibrated = 0

    def predict(self, difficulty, guess, *, variance, fresh_calibrated):
        active = self.irt if self.rule.ready(self.clean_calibrated, variance, fresh_calibrated) else self.starter
        return active.predict(difficulty, guess)

    def observe(self, outcome, difficulty, guess, *, clean, calibrated):
        self.starter.observe(outcome)
        self.irt.observe(outcome, difficulty, guess)
        if clean and calibrated:
            self.clean_calibrated += 1
