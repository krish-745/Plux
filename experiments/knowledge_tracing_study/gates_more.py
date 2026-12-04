"""Additional experimental proof gates, using the common gates.py ledger.

These are research comparators, not validated certification policies. Boundaries,
priors, item calibration and split policy must be fixed before an episode and
assessed on independent data. No fleet-wide or sequential error guarantee follows
from these implementations. Replay snapshots with the original configuration.
"""

from dataclasses import replace
from math import exp, isfinite, log, log1p, sqrt
from types import MappingProxyType

from .gates import Gate


def _finite(values):
    return all(isfinite(x) for x in values)


def _loglik(events, theta):
    result = 0.0
    for event in events:
        p = event.item.probability(theta)
        result += log(p) if event.correct else log1p(-p)
    return result


class SequentialGLR(Gate):
    """Grid approximation to log sup(H1) likelihood / sup(H0) likelihood.

    The fixed grids represent composite hypotheses on either side of cutoff;
    their finite range and resolution affect the result. Repeated checking does
    not make the configured boundary an anytime-valid error bound.
    """

    def __init__(self, version, available_families, cutoff, null_grid, alternative_grid, log_boundary):
        super().__init__(version, available_families)
        self.null_grid, self.alternative_grid = tuple(null_grid), tuple(alternative_grid)
        if (
            not self.null_grid
            or not self.alternative_grid
            or not _finite((*self.null_grid, *self.alternative_grid, cutoff, log_boundary))
            or any(x > cutoff for x in self.null_grid)
            or any(x <= cutoff for x in self.alternative_grid)
            or log_boundary <= 0
        ):
            raise ValueError("invalid GLR grids or boundary")
        self.cutoff, self.log_boundary = cutoff, log_boundary

    def statistic(self):
        return max(_loglik(self.events, t) for t in self.alternative_grid) - max(
            _loglik(self.events, t) for t in self.null_grid
        )

    def passes(self):
        return self.statistic() >= self.log_boundary


class DifficultyUncertainGridIRT(Gate):
    """Ability-grid posterior integrating independent per-item difficulty grids.

    difficulty_priors maps every eligible item id to (difficulty, weight) pairs,
    fixed externally. Missing items are rejected, not silently treated as known.
    Discrimination and guessing are fixed; correlations between item parameters
    and calibration uncertainty are not modeled. This is not a full joint 3PL
    calibration posterior or a frequentist confidence guarantee.
    """

    def __init__(self, version, available_families, grid, weights, difficulty_priors, cutoff, threshold):
        super().__init__(version, available_families)
        self.grid, weights = tuple(grid), tuple(weights)
        if (
            not self.grid
            or len(self.grid) != len(weights)
            or not _finite((*self.grid, *weights, cutoff, threshold))
            or any(w <= 0 for w in weights)
            or not 0 < threshold <= 1
        ):
            raise ValueError("invalid ability prior or threshold")
        self.log_weights = tuple(log(w) for w in weights)
        priors = {}
        for item_id, points in difficulty_priors.items():
            points = tuple((b, w) for b, w in points)
            if (
                not item_id
                or not points
                or not _finite(x for pair in points for x in pair)
                or any(w <= 0 for _, w in points)
            ):
                raise ValueError("invalid item difficulty prior")
            scale = max(w for _, w in points)
            scaled = tuple((b, w / scale) for b, w in points)
            if any(w == 0 for _, w in scaled):
                raise ValueError("difficulty weight dynamic range too large")
            total = sum(w for _, w in scaled)
            priors[item_id] = tuple((b, w / total) for b, w in scaled)
        self.difficulty_priors = MappingProxyType(priors)
        self.cutoff, self.threshold = cutoff, threshold

    def eligible(self, event):
        return super().eligible(event) and event.item.id in self.difficulty_priors

    def statistic(self):
        scores = []
        for theta, weight in zip(self.grid, self.log_weights, strict=False):
            score = weight
            for event in self.events:
                p = sum(
                    w * replace(event.item, difficulty=b).probability(theta)
                    for b, w in self.difficulty_priors[event.item.id]
                )
                p = min(1 - 1e-15, max(1e-15, p))
                score += log(p) if event.correct else log1p(-p)
            scores.append(score)
        top = max(scores)
        masses = [exp(s - top) for s in scores]
        return sum(m for t, m in zip(self.grid, masses, strict=False) if t >= self.cutoff) / sum(masses)

    def passes(self):
        return self.statistic() >= self.threshold


class ParallelElo(Gate):
    """Alternating selection and proof rating chains, starting with selection.

    Accepted even-indexed events update selection_rating; odd-indexed events
    update the independent proof rating. A picker may use selection_rating before
    presenting the next item; this class does not implement item selection.
    Assignment ignores outcomes and rejected events, and is deterministic on
    replay. This split alone does not establish unbiasedness or error control.
    """

    def __init__(self, version, available_families, initial, k, threshold, guess_aware=False):
        super().__init__(version, available_families)
        if not _finite((initial, k, threshold)) or k <= 0 or type(guess_aware) is not bool:
            raise ValueError("invalid rating parameters")
        self.initial, self.k, self.threshold, self.guess_aware = initial, k, threshold, guess_aware

    def _rating(self, parity):
        rating = self.initial
        for event in self.events[parity::2]:
            item = event.item if self.guess_aware else replace(event.item, guess=0)
            rating += self.k * (int(event.correct) - item.probability(rating))
        return rating

    def selection_rating(self):
        return self._rating(0)

    def statistic(self):
        return self._rating(1)

    def passes(self):
        return len(self.events) >= 2 and self.statistic() >= self.threshold

    def decision(self):
        proof = self.events[1::2]
        if (
            proof
            and self.events[-1].correct
            and proof[-1].correct
            and len({e.item.family for e in proof if e.correct}) >= 2
            and self.passes()
        ):
            return "PROVEN"
        if len(self.available_families) < 2:
            return "INSUFFICIENT_BANK"
        return "PROVISIONAL"


class ConservativeElo(Gate):
    """Elo rating minus a configurable information-based uncertainty margin.

    This heuristic uses accumulated 2PL information evaluated at the current
    rating and a positive prior precision. For guess-aware updates it uses the
    corresponding 3PL Bernoulli Fisher information. It is neither Glicko nor a
    calibrated confidence bound; fixed-K drift and adaptive items can invalidate
    a normal approximation. Tune and evaluate it independently.
    """

    def __init__(self, version, available_families, initial, k, threshold, prior_precision, z, guess_aware=False):
        super().__init__(version, available_families)
        if (
            not _finite((initial, k, threshold, prior_precision, z))
            or k <= 0
            or prior_precision <= 0
            or z <= 0
            or type(guess_aware) is not bool
        ):
            raise ValueError("invalid conservative rating parameters")
        self.initial, self.k, self.threshold = initial, k, threshold
        self.prior_precision, self.z, self.guess_aware = prior_precision, z, guess_aware

    def rating(self):
        rating = self.initial
        for event in self.events:
            item = event.item if self.guess_aware else replace(event.item, guess=0)
            rating += self.k * (int(event.correct) - item.probability(rating))
        return rating

    def statistic(self):
        rating = self.rating()
        information = self.prior_precision
        for event in self.events:
            item = event.item if self.guess_aware else replace(event.item, guess=0)
            p = item.probability(rating)
            derivative = item.discrimination * (p - item.guess) * (1 - p) / (1 - item.guess)
            information += derivative * derivative / (p * (1 - p))
        return rating - self.z / sqrt(information)

    def passes(self):
        return bool(self.events) and self.statistic() >= self.threshold
