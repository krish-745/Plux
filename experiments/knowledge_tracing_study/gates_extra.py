"""Additional research-only proof gates, compatible with :mod:`gates`.

All inherit its evidence filter, two-family bar, latest-success rule and snapshot
format. Each instance is one proof episode; thresholds and model parameters must
be fixed independently of its responses. None establishes real-world mastery,
calibration, fleet-wide error control, or validity under dependent observations.
The Bernoulli methods ignore item difficulty and assume a common success rate;
adaptive selection of heterogeneous items can make that assumption untenable.
"""

from math import exp, isfinite, lgamma, log, log1p, sqrt
from statistics import NormalDist

from .gates import Gate


def _probability(x, name, *, closed=False):
    if not isfinite(x) or not (0 <= x <= 1 if closed else 0 < x < 1):
        raise ValueError(f"invalid {name}")


class BetaBinomial(Gate):
    """Posterior P(p >= cutoff) with an integer Beta prior and iid Bernoulli data.

    The tail is computed exactly up to floating-point error using the finite
    beta/binomial identity. Posterior probability is not a frequentist bound.
    Integer prior shapes keep the implementation dependency-free.
    """

    def __init__(self, version, available_families, a, b, cutoff, threshold):
        super().__init__(version, available_families)
        if type(a) is not int or type(b) is not int or a < 1 or b < 1:
            raise ValueError("prior shapes must be positive integers")
        _probability(cutoff, "cutoff")
        _probability(threshold, "threshold", closed=True)
        self.a, self.b, self.cutoff, self.threshold = a, b, cutoff, threshold

    def statistic(self):
        successes = sum(e.correct for e in self.events)
        a = self.a + successes
        b = self.b + len(self.events) - successes
        n = a + b - 1
        # P(Binomial(n, cutoff) <= a-1), in log space.
        terms = [
            lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(self.cutoff) + (n - k) * log1p(-self.cutoff)
            for k in range(a)
        ]
        top = max(terms)
        return min(1.0, exp(top + log(sum(exp(t - top) for t in terms))))

    def passes(self):
        return self.statistic() >= self.threshold


class WilsonLowerBound(Gate):
    """One-sided Wilson score lower bound for a fixed sample size.

    The normal approximation is not exact and repeated monitoring invalidates
    its ordinary fixed-sample coverage interpretation. Ignores item parameters.
    """

    def __init__(self, version, available_families, cutoff, alpha):
        super().__init__(version, available_families)
        _probability(cutoff, "cutoff", closed=True)
        _probability(alpha, "alpha")
        if alpha >= 0.5:
            raise ValueError("alpha must be less than 0.5")
        self.cutoff, self.alpha = cutoff, alpha
        self.z = NormalDist().inv_cdf(1 - alpha)
        if not isfinite(self.z):
            raise ValueError("alpha is too small for floating-point precision")

    def statistic(self):
        n = len(self.events)
        if not n:
            return 0.0
        p = sum(e.correct for e in self.events) / n
        z2 = self.z**2
        return (p + z2 / (2 * n) - self.z * sqrt(p * (1 - p) / n + z2 / (4 * n * n))) / (1 + z2 / n)

    def passes(self):
        return bool(self.events) and self.statistic() >= self.cutoff


class HoeffdingConfidenceSequence(Gate):
    """Time-uniform lower bound using Hoeffding and a summable alpha schedule.

    Valid under independent bounded observations sharing a fixed mean; more
    generally conditional means must equal that mean. The union bound covers
    all sample sizes within one episode, not multiple episodes or learners.
    This is conservative, and a bound may be negative before clipping to zero.
    """

    def __init__(self, version, available_families, cutoff, alpha):
        super().__init__(version, available_families)
        _probability(cutoff, "cutoff", closed=True)
        _probability(alpha, "alpha")
        self.cutoff, self.alpha = cutoff, alpha

    def statistic(self):
        n = len(self.events)
        if not n:
            return 0.0
        mean = sum(e.correct for e in self.events) / n
        # alpha_n = alpha / (n(n+1)); its sum over n >= 1 is alpha.
        radius = sqrt((log(n) + log(n + 1) - log(self.alpha)) / (2 * n))
        return max(0.0, mean - radius)

    def passes(self):
        return bool(self.events) and self.statistic() >= self.cutoff


class BernoulliMixtureE(Gate):
    """Log mixture likelihood ratio for a common Bernoulli cutoff null.

    The null is conditional P(correct | past) <= cutoff at every step, with
    fixed alternatives above cutoff and predictable eligibility/item choice.
    Under that null the mixture is a nonnegative supermartingale; crossing
    1/alpha controls the probability of any crossing in this one episode.
    This does not survive unbudgeted resets, data-dependent alternative choice,
    or invalid cutoff assumptions. Item parameters are deliberately ignored.
    """

    def __init__(self, version, available_families, cutoff, alternatives, weights, alpha):
        super().__init__(version, available_families)
        _probability(cutoff, "cutoff")
        _probability(alpha, "alpha")
        self.alternatives, weights = tuple(alternatives), tuple(weights)
        if (
            not weights
            or len(weights) != len(self.alternatives)
            or any(not isfinite(q) or not cutoff <= q < 1 for q in self.alternatives)
            or any(not isfinite(w) or w <= 0 for w in weights)
        ):
            raise ValueError("invalid mixture")
        scale = max(weights)
        scaled = [w / scale for w in weights]
        if any(w == 0 for w in scaled):
            raise ValueError("weight dynamic range too large")
        total = sum(scaled)
        self.weights = tuple(w / total for w in scaled)
        if any(w == 0 for w in self.weights):
            raise ValueError("weight dynamic range too large")
        self.cutoff, self.alpha = cutoff, alpha

    def statistic(self):
        successes = sum(e.correct for e in self.events)
        failures = len(self.events) - successes
        terms = [
            log(w) + successes * (log(q) - log(self.cutoff)) + failures * (log1p(-q) - log1p(-self.cutoff))
            for q, w in zip(self.alternatives, self.weights, strict=False)
        ]
        top = max(terms)
        return top + log(sum(exp(t - top) for t in terms))

    def passes(self):
        return self.statistic() >= -log(self.alpha)


class TwoStateBayes(Gate):
    """Static known/unknown latent-state posterior with guess and slip.

    Conditional independence and constant state are assumed throughout the
    proof episode. This is Bayesian evidence accumulation without BKT learning
    transitions; it must not be interpreted as a validated mastery probability.
    """

    def __init__(self, version, available_families, prior, guess, slip, threshold):
        super().__init__(version, available_families)
        for name, value in (("prior", prior), ("guess", guess), ("slip", slip)):
            _probability(value, name)
        _probability(threshold, "threshold", closed=True)
        if guess + slip >= 1:
            raise ValueError("known state must have higher success probability")
        self.prior, self.guess, self.slip, self.threshold = prior, guess, slip, threshold

    def statistic(self):
        successes = sum(e.correct for e in self.events)
        failures = len(self.events) - successes
        odds = (
            log(self.prior)
            - log1p(-self.prior)
            + successes * (log1p(-self.slip) - log(self.guess))
            + failures * (log(self.slip) - log1p(-self.guess))
        )
        return 1 / (1 + exp(-odds)) if odds >= 0 else exp(odds) / (1 + exp(odds))

    def passes(self):
        return self.statistic() >= self.threshold
