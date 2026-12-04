"""Offline probabilistic baselines. No model consumes held-out outcomes at fit time."""

from __future__ import annotations

import math

import numpy as np


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, x))))


class Counts:
    def __init__(self, coefficients, recent=False):
        self.coef = np.asarray(coefficients)
        self.recent = recent
        self.wins = self.losses = self.trace = 0.0

    def features(self, difficulty):
        result = [1.0, difficulty, math.log1p(self.wins), math.log1p(self.losses)]
        if self.recent:
            result.append(self.trace)
        return np.asarray(result)

    def predict(self, difficulty, guess=0.0):
        return guess + (1.0 - guess) * sigmoid(float(self.features(difficulty) @ self.coef))

    def observe(self, outcome):
        self.wins += outcome
        self.losses += 1 - outcome
        self.trace = 0.7 * self.trace + (2 * outcome - 1)


def fit_counts(histories, recent=False, iterations=100, penalty=1.0):
    """Fit the floor-aware Bernoulli likelihood with regularization by gradient descent.

    Histories contain (difficulty, guessing floor, binary outcome), chronologically.
    """
    size = 5 if recent else 4
    x, y, c = [], [], []
    for history in histories:
        state = Counts([0.0] * size, recent)
        for difficulty, guess, outcome in history:
            x.append(state.features(difficulty))
            y.append(outcome)
            c.append(guess)
            state.observe(outcome)
    if not x:
        raise ValueError("no training observations")
    x, y, c = np.asarray(x), np.asarray(y), np.asarray(c)
    beta = np.zeros(size)
    regularizer = np.array([0.01] + [penalty] * (size - 1))

    # Backtracking ensures the objective decreases even with nonzero guessing floors.
    def objective(b):
        q = 1 / (1 + np.exp(-np.clip(x @ b, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-12, 1 - 1e-12)
        return float(-np.sum(y * np.log(p) + (1 - y) * np.log1p(-p)) + 0.5 * np.sum(regularizer * b * b))

    for _ in range(iterations):
        q = 1 / (1 + np.exp(-np.clip(x @ beta, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-12, 1 - 1e-12)
        grad = x.T @ ((p - y) * (1 - c) * q * (1 - q) / (p * (1 - p))) + regularizer * beta
        old = objective(beta)
        step = 1.0 / max(1.0, len(y))
        for _ in range(20):
            candidate = beta - step * grad
            if objective(candidate) <= old:
                break
            step *= 0.5
        if np.linalg.norm(candidate - beta) < 1e-8:
            break
        beta = candidate
    return tuple(float(v) for v in beta)


class GridIRT:
    def __init__(self, variance=1.0, size=41):
        self.points = np.linspace(-4, 4, size)
        self.mass = np.exp(-(self.points**2) / (2 * variance))
        self.mass /= self.mass.sum()

    def likelihood(self, difficulty, guess):
        return guess + (1 - guess) / (1 + np.exp(-(self.points - difficulty)))

    def predict(self, difficulty, guess=0.0):
        return float(self.mass @ self.likelihood(difficulty, guess))

    def observe(self, outcome, difficulty, guess=0.0):
        p = self.likelihood(difficulty, guess)
        self.mass *= p if outcome else 1 - p
        self.mass /= self.mass.sum()


class LaplaceIRT:
    """Prototype 2 belief update, with explicitly chosen experimental start variance."""

    def __init__(self, variance=1.0):
        from experiments.prototype_2.config import Config

        self.config = Config()
        self.theta, self.variance = 0.0, variance

    def predict(self, difficulty, guess=0.0):
        from experiments.prototype_2.belief import p_right

        return p_right(self.theta, 1.0, difficulty, guess, self.variance)

    def observe(self, outcome, difficulty, guess=0.0):
        from experiments.prototype_2.belief import update

        result = update(self.theta, self.variance, outcome, 1.0, 1.0, difficulty, guess, self.config)
        self.theta, self.variance = result.theta, result.var


class Elo:
    def __init__(self, guess_aware=True):
        self.rating, self.n, self.guess_aware = 0.0, 0, guess_aware

    def predict(self, difficulty, guess=0.0):
        guess = guess if self.guess_aware else 0.0
        return guess + (1 - guess) * sigmoid(self.rating - difficulty)

    def observe(self, outcome, difficulty, guess=0.0):
        self.rating += max(0.2, 1 / math.sqrt(self.n + 1)) * (outcome - self.predict(difficulty, guess))
        self.n += 1


class BKT:
    def __init__(self, prior=0.45, learning=0.06, slip=0.12):
        self.p, self.learning, self.slip = prior, learning, slip

    def predict(self, difficulty, guess=0.0):
        return self.p * (1 - self.slip) + (1 - self.p) * guess

    def observe(self, outcome, difficulty, guess=0.0):
        likelihood = (1 - self.slip) if outcome else self.slip
        other = guess if outcome else 1 - guess
        den = self.p * likelihood + (1 - self.p) * other
        self.p = self.p * likelihood / den if den else self.p
        self.p += (1 - self.p) * self.learning
