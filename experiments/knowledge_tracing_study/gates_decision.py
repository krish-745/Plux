"""Bounded experimental stopping rules for a known, frozen item sequence.

Priors, costs, bounds and item parameters are supplied and calibrated externally.
The fixed-grid IRT model assumes stable ability and conditionally independent
responses. Neither rule supplies a certification or error-rate guarantee.
"""

from math import exp, isfinite, log, log1p

from .gates import Gate, Item


class _FrozenGridGate(Gate):
    def __init__(self, version, bank, grid, weights, cutoff):
        self.bank = tuple(bank)
        self.grid, weights = tuple(grid), tuple(weights)
        if (
            not self.bank
            or any(not isinstance(i, Item) or i.version != version for i in self.bank)
            or len({i.id for i in self.bank}) != len(self.bank)
            or not self.grid
            or len(self.grid) != len(weights)
            or any(not isfinite(x) for x in (*self.grid, *weights, cutoff))
            or any(w <= 0 for w in weights)
            or not any(t < cutoff for t in self.grid)
            or not any(t >= cutoff for t in self.grid)
        ):
            raise ValueError("invalid frozen bank or grid prior")
        super().__init__(version, {i.family for i in self.bank})
        self.log_weights = tuple(log(w) for w in weights)
        self.cutoff = cutoff

    def eligible(self, event):
        return (
            super().eligible(event)
            and len(self.events) < len(self.bank)
            and event.item == self.bank[len(self.events)]
            and self.decision() == "PROVISIONAL"
        )

    def _posterior(self, extra=None):
        scores = []
        for theta, weight in zip(self.grid, self.log_weights, strict=False):
            score = weight
            for item, correct in [(e.item, e.correct) for e in self.events] + ([] if extra is None else [extra]):
                p = item.probability(theta)
                score += log(p) if correct else log1p(-p)
            scores.append(score)
        top = max(scores)
        masses = [exp(s - top) for s in scores]
        total = sum(masses)
        return tuple(m / total for m in masses)

    def _mass(self, posterior):
        return sum(w for t, w in zip(self.grid, posterior, strict=False) if t >= self.cutoff)

    def statistic(self):
        return self._mass(self._posterior())

    def _bar(self, extra=None):
        evidence = [(e.item.family, e.correct) for e in self.events]
        if extra is not None:
            evidence.append((extra[0].family, extra[1]))
        return bool(evidence) and evidence[-1][1] and len({f for f, correct in evidence if correct}) >= 2

    def reason(self):
        return {
            "PROVEN": "common evidence bar and experimental stopping rule met",
            "REJECTED": "experimental stopping rule favors rejection",
            "DEFERRED": "experimental rule defers the decision",
            "INSUFFICIENT_BANK": "fewer than two eligible families in declared bank",
            "PROVISIONAL": "additional evidence required",
        }[self.decision()]


class BayesianDecisionRisk(_FrozenGridGate):
    """One-step Bayes risk lookahead with a finite bank and a deferral cost.

    False pass/reject costs and question and deferral costs are externally set.
    At each step compare immediate actions with the expected best terminal risk
    after the next item, plus its cost; this is not full-horizon optimization.
    Ties prefer continuing, then deferral, then rejection over proof.
    """

    def __init__(
        self, version, bank, grid, weights, cutoff, false_pass_cost, false_reject_cost, question_cost, defer_cost
    ):
        super().__init__(version, bank, grid, weights, cutoff)
        costs = (false_pass_cost, false_reject_cost, question_cost, defer_cost)
        if any(not isfinite(c) or c < 0 for c in costs) or not false_pass_cost or not false_reject_cost:
            raise ValueError("invalid decision costs")
        self.false_pass_cost, self.false_reject_cost, self.question_cost, self.defer_cost = costs

    def _risks(self, posterior, bar):
        mass = self._mass(posterior)
        return {
            "PROVEN": self.false_pass_cost * (1 - mass) if bar else float("inf"),
            "REJECTED": self.false_reject_cost * mass,
            "DEFERRED": self.defer_cost,
        }

    def _choice(self):
        posterior = self._posterior()
        risks = self._risks(posterior, self._bar())
        if len(self.events) < len(self.bank):
            item = self.bank[len(self.events)]
            p = sum(w * item.probability(t) for t, w in zip(self.grid, posterior, strict=False))
            risks["PROVISIONAL"] = self.question_cost + sum(
                chance * min(self._risks(self._posterior((item, outcome)), self._bar((item, outcome))).values())
                for outcome, chance in ((True, p), (False, 1 - p))
            )
        order = ("PROVISIONAL", "DEFERRED", "REJECTED", "PROVEN")
        return min((s for s in order if s in risks), key=risks.get)

    def passes(self):
        return self._choice() == "PROVEN"

    def decision(self):
        return "INSUFFICIENT_BANK" if len(self.available_families) < 2 else self._choice()


class ConfidenceBoundCurtailment(_FrozenGridGate):
    """Curtail a fixed-score assessment using posterior-grid predictive bounds.

    Equal-tail posterior quantiles bound ability; at those points the independent
    item model gives lower/upper probabilities of reaching required successes.
    These model-based bounds are not confidence sequences or coverage guarantees.
    Pass still requires the common evidence bar; unresolved endpoints defer.
    """

    def __init__(
        self,
        version,
        bank,
        grid,
        weights,
        cutoff,
        required_successes,
        tail_probability,
        pass_probability,
        reject_probability,
    ):
        super().__init__(version, bank, grid, weights, cutoff)
        if (
            type(required_successes) is not int
            or not 1 <= required_successes <= len(self.bank)
            or not all(isfinite(x) for x in (tail_probability, pass_probability, reject_probability))
            or not 0 < tail_probability < 0.5
            or not 0 <= reject_probability < pass_probability <= 1
        ):
            raise ValueError("invalid curtailment parameters")
        self.required_successes = required_successes
        self.tail_probability, self.pass_probability, self.reject_probability = (
            tail_probability,
            pass_probability,
            reject_probability,
        )

    def _quantile(self, posterior, q):
        cumulative = 0.0
        points = sorted(zip(self.grid, posterior, strict=False))
        for theta, weight in points:
            cumulative += weight
            if cumulative >= q:
                return theta
        return points[-1][0]

    def _completion_probability(self, theta):
        needed = self.required_successes - sum(e.correct for e in self.events)
        if needed <= 0:
            return 1.0
        remaining = self.bank[len(self.events) :]
        if needed > len(remaining):
            return 0.0
        counts = [1.0] + [0.0] * len(remaining)
        for i, item in enumerate(remaining):
            p = item.probability(theta)
            for k in range(i + 1, -1, -1):
                counts[k] = counts[k] * (1 - p) + (counts[k - 1] * p if k else 0)
        return min(1.0, sum(counts[needed:]))

    def bounds(self):
        posterior = self._posterior()
        return tuple(
            self._completion_probability(self._quantile(posterior, q))
            for q in (self.tail_probability, 1 - self.tail_probability)
        )

    def passes(self):
        return self.bounds()[0] >= self.pass_probability

    def decision(self):
        if len(self.available_families) < 2:
            return "INSUFFICIENT_BANK"
        lower, upper = self.bounds()
        if self._bar() and lower >= self.pass_probability:
            return "PROVEN"
        if upper <= self.reject_probability:
            return "REJECTED"
        return "DEFERRED" if len(self.events) == len(self.bank) else "PROVISIONAL"
