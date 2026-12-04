"""Experimental proof-only comparators; none is a validated certification policy.

One instance represents one learner, skill and proof episode. Item parameters are
fixed and supplied externally. Conditional independence and stable ability during
verification are modeling assumptions, not properties established by this code.
An evidence crossing is not a fleet false-discovery guarantee. Do not reset an
e-process and reuse its alpha without a separately justified error budget.
"""

from dataclasses import asdict, dataclass
from math import exp, isfinite, log, log1p


@dataclass(frozen=True)
class Item:
    id: str
    family: str
    version: str
    difficulty: float
    discrimination: float = 1.0
    guess: float = 0.0

    def __post_init__(self):
        if (
            not all((self.id, self.family, self.version))
            or not all(isfinite(x) for x in (self.difficulty, self.discrimination, self.guess))
            or self.discrimination <= 0
            or not 0 <= self.guess < 1
        ):
            raise ValueError("invalid calibrated item")

    def probability(self, theta):
        x = self.discrimination * (theta - self.difficulty)
        s = 1 / (1 + exp(-x)) if x >= 0 else exp(x) / (1 + exp(x))
        # Avoid log(0) for finite but extreme inputs.
        return min(1 - 1e-15, max(1e-15, self.guess + (1 - self.guess) * s))


@dataclass(frozen=True)
class Response:
    event_id: str
    item: Item
    correct: bool
    fresh: bool
    unassisted: bool
    first_attempt: bool
    deterministic: bool
    # Caller must determine whether the response was rapid/random or otherwise invalid.
    valid: bool


class Gate:
    def __init__(self, version, available_families):
        if not version or any(not f for f in available_families):
            raise ValueError("bank version and family identifiers required")
        self.version = version
        self.available_families = frozenset(available_families)
        self.events = []
        self._ids = set()
        self._items = set()

    def eligible(self, event):
        return (
            isinstance(event, Response)
            and isinstance(event.item, Item)
            and isinstance(event.correct, bool)
            and bool(event.event_id)
            and all(
                x is True
                for x in (event.fresh, event.unassisted, event.first_attempt, event.deterministic, event.valid)
            )
            and event.item.version == self.version
            and event.item.family in self.available_families
            and event.event_id not in self._ids
            and event.item.id not in self._items
        )

    def update(self, event):
        if not self.eligible(event):
            return False
        self.events.append(event)
        self._ids.add(event.event_id)
        self._items.add(event.item.id)
        return True

    def statistic(self):
        raise NotImplementedError

    def passes(self):
        raise NotImplementedError

    def decision(self):
        if len({e.item.family for e in self.events if e.correct}) >= 2 and self.events[-1].correct and self.passes():
            return "PROVEN"
        if len(self.available_families) < 2:
            return "INSUFFICIENT_BANK"
        return "PROVISIONAL"

    def reason(self):
        state = self.decision()
        if state == "INSUFFICIENT_BANK":
            return "fewer than two eligible families in declared bank"
        if state == "PROVEN":
            return "common evidence bar and experimental threshold met"
        return "common evidence bar or experimental threshold not met"

    def snapshot(self):
        """Serializable proof ledger; reconstruct by replay with the same configuration."""
        return {
            "version": self.version,
            "available_families": sorted(self.available_families),
            "events": [asdict(e) for e in self.events],
            "decision": self.decision(),
            "statistic": self.statistic(),
        }


class FixedRule(Gate):
    """At least k successes in the last n, or k consecutive successes if streak=True."""

    def __init__(self, version, available_families, k, n, streak=False):
        super().__init__(version, available_families)
        if type(k) is not int or type(n) is not int or not 1 <= k <= n:
            raise ValueError("require 1 <= k <= n")
        self.k, self.n, self.streak = k, n, streak

    def statistic(self):
        return sum(e.correct for e in self.events[-(self.k if self.streak else self.n) :])

    def passes(self):
        size = self.k if self.streak else self.n
        return len(self.events) >= size and self.statistic() >= self.k


class GridIRT(Gate):
    """Discrete 3PL posterior with a caller-specified fixed proof-only prior.

    This is numerical grid inference, not exact continuous IRT; posterior mass
    and its threshold have no automatic frequentist error guarantee.
    """

    def __init__(self, version, available_families, grid, weights, cutoff, threshold):
        super().__init__(version, available_families)
        self.grid, self.weights = tuple(grid), tuple(weights)
        if (
            not self.grid
            or len(self.grid) != len(self.weights)
            or any(not isfinite(x) for x in self.grid)
            or any(not isfinite(w) or w <= 0 for w in self.weights)
            or not isfinite(cutoff)
            or not 0 < threshold <= 1
        ):
            raise ValueError("invalid grid, prior, cutoff or threshold")
        self.cutoff, self.threshold = cutoff, threshold

    def statistic(self):
        scores = []
        for theta, weight in zip(self.grid, self.weights, strict=False):
            score = log(weight)
            for e in self.events:
                p = e.item.probability(theta)
                score += log(p) if e.correct else log1p(-p)
            scores.append(score)
        top = max(scores)
        masses = [exp(v - top) for v in scores]
        return sum(m for t, m in zip(self.grid, masses, strict=False) if t >= self.cutoff) / sum(masses)

    def passes(self):
        return self.statistic() >= self.threshold


class Elo(Gate):
    """Experimental fixed-K online rating; optional 3PL expected-score floor.

    This is an Elo-style score update, not an ability posterior or a faithful
    reproduction of the historical Fast-K implementations.
    """

    def __init__(self, version, available_families, initial, k, threshold, guess_aware=False):
        super().__init__(version, available_families)
        if not all(isfinite(x) for x in (initial, k, threshold)) or k <= 0:
            raise ValueError("invalid rating parameters")
        self.initial, self.k, self.threshold, self.guess_aware = initial, k, threshold, guess_aware

    def statistic(self):
        rating = self.initial
        for e in self.events:
            item = (
                e.item
                if self.guess_aware
                else Item(e.item.id, e.item.family, e.item.version, e.item.difficulty, e.item.discrimination, 0)
            )
            rating += self.k * (int(e.correct) - item.probability(rating))
        return rating

    def passes(self):
        return self.statistic() >= self.threshold


class SPRT(Gate):
    """Log likelihood ratio for two fixed abilities; no forced terminal pass.

    The upper boundary is configured explicitly. A lower boundary and a cap
    should be handled by the surrounding assessment policy as deferral/practice.
    """

    def __init__(self, version, available_families, theta0, theta1, log_boundary):
        super().__init__(version, available_families)
        if not all(isfinite(x) for x in (theta0, theta1, log_boundary)) or theta0 >= theta1 or log_boundary <= 0:
            raise ValueError("invalid SPRT parameters")
        self.theta0, self.theta1, self.log_boundary = theta0, theta1, log_boundary

    def statistic(self):
        total = 0.0
        for e in self.events:
            p, q = e.item.probability(self.theta0), e.item.probability(self.theta1)
            total += log(q / p) if e.correct else log1p(-q) - log1p(-p)
        return total

    def passes(self):
        return self.statistic() >= self.log_boundary


class MixtureEProcess(Gate):
    """Fixed mixture of likelihood ratios against a cutoff null.

    Anytime validity requires each conditional null success probability to be
    bounded by the supplied item's cutoff probability, predictable item choice,
    fixed alternatives and no unbudgeted episode resets. Estimated calibration,
    dependence or changing ability can violate these conditions.
    """

    def __init__(self, version, available_families, cutoff, alternatives, weights, alpha):
        super().__init__(version, available_families)
        self.alternatives, weights = tuple(alternatives), tuple(weights)
        if (
            not isfinite(cutoff)
            or not 0 < alpha < 1
            or not self.alternatives
            or len(weights) != len(self.alternatives)
            or any(not isfinite(t) or t < cutoff for t in self.alternatives)
            or any(not isfinite(w) or w <= 0 for w in weights)
        ):
            raise ValueError("invalid mixture parameters")
        scale = max(weights)
        scaled = tuple(w / scale for w in weights)
        self.weights = tuple(w / sum(scaled) for w in scaled)
        self.cutoff, self.alpha = cutoff, alpha

    def statistic(self):
        # Log e-value avoids overflow on long sequences.
        terms = []
        for theta, weight in zip(self.alternatives, self.weights, strict=False):
            value = log(weight)
            for e in self.events:
                p, q = e.item.probability(self.cutoff), e.item.probability(theta)
                value += log(q / p) if e.correct else log1p(-q) - log1p(-p)
            terms.append(value)
        top = max(terms)
        return top + log(sum(exp(t - top) for t in terms))

    def passes(self):
        return self.statistic() >= -log(self.alpha)
