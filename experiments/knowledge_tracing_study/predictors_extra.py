"""Additional offline predictors; callers must split learners before fitting.

TimeLKT timestamps are numeric seconds on a consistent clock, or None. Histories
are ordered (difficulty, guess, outcome, timestamp) tuples; BKT histories omit
the timestamp. Each history represents one learner and skill.
"""

import math

import numpy as np

from .predictors import BKT, Counts, GridIRT, sigmoid


class TimeLKT(Counts):
    """Counts and recency features plus log elapsed days and missing-gap flag."""

    def __init__(self, coefficients):
        if len(coefficients) != 7:
            raise ValueError("expected seven coefficients")
        super().__init__(coefficients, recent=True)
        self.last_timestamp = None

    def features(self, difficulty, timestamp=None):
        if timestamp is not None and not math.isfinite(timestamp):
            raise ValueError("timestamp must be finite or None")
        missing = timestamp is None or self.last_timestamp is None
        if not missing and timestamp < self.last_timestamp:
            raise ValueError("timestamps must be chronological")
        gap = 0.0 if missing else math.log1p((timestamp - self.last_timestamp) / 86400)
        return np.append(super().features(difficulty), [gap, float(missing)])

    def predict(self, difficulty, guess=0.0, timestamp=None):
        return guess + (1 - guess) * sigmoid(float(self.features(difficulty, timestamp) @ self.coef))

    def observe(self, outcome, timestamp=None):
        self.features(0, timestamp)  # validate before changing state
        super().observe(outcome)
        # An unknown event time breaks the chain; do not invent a gap.
        self.last_timestamp = timestamp


def fit_time_lkt(histories, iterations=200, penalty=1.0):
    """Fit a regularized, guessing-floor-aware likelihood on training histories."""
    x, y, c = [], [], []
    for history in histories:
        state = TimeLKT([0.0] * 7)
        for difficulty, guess, outcome, timestamp in history:
            if outcome not in (0, 1) or not 0 <= guess < 1:
                raise ValueError("outcomes must be binary and guesses in [0, 1)")
            x.append(state.features(difficulty, timestamp))
            y.append(outcome)
            c.append(guess)
            state.observe(outcome, timestamp)
    if not x:
        raise ValueError("no training observations")
    if penalty < 0 or iterations < 0:
        raise ValueError("invalid fitting parameters")
    x, y, c = np.asarray(x), np.asarray(y), np.asarray(c)
    regularizer = np.array([0.01] + [penalty] * 6)
    beta = np.zeros(7)

    def objective(b):
        q = 1 / (1 + np.exp(-np.clip(x @ b, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-12, 1 - 1e-12)
        return float(-np.sum(y * np.log(p) + (1 - y) * np.log1p(-p)) + 0.5 * np.sum(regularizer * b * b))

    for _ in range(iterations):
        q = 1 / (1 + np.exp(-np.clip(x @ beta, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-12, 1 - 1e-12)
        grad = x.T @ ((p - y) * (1 - c) * q * (1 - q) / (p * (1 - p))) + regularizer * beta
        step, old = 1 / max(1, len(y)), objective(beta)
        for _ in range(30):
            candidate = beta - step * grad
            if objective(candidate) <= old:
                break
            step *= 0.5
        if np.linalg.norm(candidate - beta) < 1e-8:
            break
        beta = candidate
    return tuple(float(v) for v in beta)


def bkt_log_likelihood(histories, prior, learning, slip):
    """Sequential marginal log likelihood with item-specific known guess floors."""
    if not all(0 < p < 1 for p in (prior, learning, slip)):
        raise ValueError("BKT parameters must be strictly between 0 and 1")
    total, count = 0.0, 0
    for history in histories:
        model = BKT(prior, learning, slip)
        for difficulty, guess, outcome in history:
            if outcome not in (0, 1) or not 0 <= guess < 1:
                raise ValueError("outcomes must be binary and guesses in [0, 1)")
            p = model.predict(difficulty, guess)
            total += math.log(p if outcome else 1 - p)
            model.observe(outcome, difficulty, guess)
            count += 1
    if not count:
        raise ValueError("no training observations")
    return total


def fit_bkt(histories, iterations=80):
    """Deterministic bounded coordinate search for (prior, learning, slip).

    Guess probabilities are observed item properties, not estimated parameters.
    All trajectories are materialized so generators can be replayed safely.
    """
    histories = [tuple(history) for history in histories]
    if iterations < 0:
        raise ValueError("iterations must be nonnegative")
    params = np.array([0.45, 0.06, 0.12])
    best = bkt_log_likelihood(histories, *params)
    step = 0.2
    for _ in range(iterations):
        improved = False
        for index in range(3):
            for direction in (-1, 1):
                candidate = params.copy()
                candidate[index] = np.clip(candidate[index] + direction * step, 0.001, 0.999)
                score = bkt_log_likelihood(histories, *candidate)
                if score > best + 1e-12:
                    params, best, improved = candidate, score, True
        if not improved:
            step *= 0.5
            if step < 1e-5:
                break
    return tuple(float(v) for v in params)


class DiagnosticIRT(GridIRT):
    """Grid IRT with expected posterior entropy reduction, in nats."""

    def information_gain(self, difficulty, guess=0.0):
        if not 0 <= guess < 1:
            raise ValueError("guess must be in [0, 1)")
        p = self.likelihood(difficulty, guess)
        marginal = float(self.mass @ p)

        # Mutual information between theta and the next binary outcome.
        def entropy(values):
            values = np.clip(values, 1e-15, 1 - 1e-15)
            return -values * np.log(values) - (1 - values) * np.log1p(-values)

        return max(0.0, float(entropy(marginal) - self.mass @ entropy(p)))
