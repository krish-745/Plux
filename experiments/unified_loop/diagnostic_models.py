"""Short diagnostic belief models with explicit handoff into Prototype 2 IRT."""

from functools import lru_cache
from math import log1p, sqrt

import numpy as np

from experiments.prototype_2 import belief


@lru_cache(maxsize=None)
def grid_values(size):
    return np.linspace(-4.0, 4.0, size)


@lru_cache(maxsize=4096)
def grid_likelihood(item, size):
    points = grid_values(size)
    return item.c + (1 - item.c) / (1 + np.exp(-item.a * (points - item.b)))


@lru_cache(maxsize=8)
def grid_diffusion(size, variance):
    points = grid_values(size)
    kernel = np.exp(-((points[:, None] - points[None, :]) ** 2) / (2 * variance))
    return kernel / kernel.sum(axis=1, keepdims=True)


class Grid:
    """Discrete Bayes with per-item 3PL likelihood and within-diagnostic process noise."""

    def __init__(self, theta, variance, process_noise=0.0, size=41):
        self.points = grid_values(size)
        self.mass = np.exp(-((self.points - theta) ** 2) / (2 * variance))
        self.mass /= self.mass.sum()
        self.process_noise = process_noise

    def moments(self):
        mean = self.mass @ self.points
        return float(mean), float(self.mass @ ((self.points - mean) ** 2))

    def predict(self, item):
        return float(self.mass @ grid_likelihood(item, len(self.points)))

    def score(self, item):
        # Law of total variance. Var(E[theta | response]) is the expected variance reduction.
        p = grid_likelihood(item, len(self.points))
        success = float(self.mass @ p)
        cov = float((self.mass * (self.points - self.mass @ self.points)) @ p)
        return cov * cov / max(success * (1.0 - success), belief.EPS)

    def observe(self, item, correct, weight=1.0):
        if not weight:
            return
        if self.process_noise:
            self.mass = self.mass @ grid_diffusion(len(self.points), self.process_noise)
        likelihood = grid_likelihood(item, len(self.points))
        self.mass *= (likelihood if correct else (1 - likelihood)) ** weight
        self.mass /= self.mass.sum()


class Laplace:
    def __init__(self, theta, variance, cfg):
        self.theta, self.variance, self.cfg = theta, variance, cfg

    def predict(self, item):
        return belief.p_right(self.theta, item.a, item.b, item.c, self.variance)

    def observe(self, item, correct, weight=1.0):
        if weight:
            out = belief.update(self.theta, self.variance, float(correct), weight, item.a, item.b, item.c, self.cfg)
            self.theta, self.variance = out.theta, out.var


class Elo:
    def __init__(self, theta, *, fast, guess_aware):
        self.theta = theta
        self.fast = fast
        self.guess_aware = guess_aware
        self.n = 0

    def predict(self, item):
        return belief.p_right(self.theta, item.a, item.b, item.c if self.guess_aware else 0.0)

    def observe(self, item, correct, weight=1.0):
        if weight:
            k = max(0.20, 1.0 / sqrt(self.n + 1)) if self.fast else 0.40
            self.theta += k * weight * (float(correct) - self.predict(item))
            self.n += 1


class Bkt:
    """Pooled two-state BKT. The guessing emission varies by format, not difficulty."""

    def __init__(self, p_init=0.45, transition=0.06, slip=0.12):
        self.mastery, self.transition, self.slip = p_init, transition, slip

    def predict(self, item):
        return self.mastery * (1 - self.slip) + (1 - self.mastery) * item.c

    def observe(self, item, correct, weight=1.0):
        if weight:
            learned = 1 - self.slip if correct else self.slip
            unlearned = item.c if correct else 1 - item.c
            high = self.mastery * learned ** weight
            low = (1 - self.mastery) * unlearned ** weight
            posterior = high / (high + low)
            self.mastery = posterior + (1 - posterior) * self.transition * weight


class Counts:
    """Regularized logistic PFA or LKT, fitted once to development probes."""

    def __init__(self, coefficients, recent):
        self.coefficients, self.recent = coefficients, recent
        self.wins = self.losses = 0.0
        self.trace = 0.0

    def features(self, item):
        features = (1.0, item.b, item.c, log1p(self.wins), log1p(self.losses))
        return (*features, self.trace) if self.recent else features

    def predict(self, item):
        return belief.sigmoid(sum(w * x for w, x in zip(self.coefficients, self.features(item), strict=True)))

    def observe(self, item, correct, weight=1.0):
        if weight:
            self.wins += weight * correct
            self.losses += weight * (not correct)
            self.trace = 0.5 * self.trace + weight * (1 if correct else -1)


def fit_counts(histories, recent):
    size = 6 if recent else 5
    features, labels = [], []
    for history in histories:
        state = Counts((0.0,) * size, recent)
        for item, correct in history:
            if correct is not None:
                features.append(state.features(item))
                labels.append(correct)
                state.observe(item, correct)
    x, y = np.asarray(features, dtype=float), np.asarray(labels, dtype=float)
    penalty = np.diag([0.01] + [2.0] * (size - 1))
    coefficients = np.zeros(size)
    for _ in range(12):
        p = 1 / (1 + np.exp(-np.clip(x @ coefficients, -40, 40)))
        weighted_x = x * (p * (1 - p))[:, None]
        step = np.linalg.solve(x.T @ weighted_x + penalty, x.T @ (y - p) - penalty @ coefficients)
        coefficients += step
        if np.linalg.norm(step) < 1e-8:
            break
    return tuple(coefficients)


class Handoff:
    """The starter selects early items. IRT learns from those same responses once."""

    def __init__(self, starter, irt, after, *, project_grid=False):
        self.starter, self.irt, self.after = starter, irt, after
        self.project_grid = project_grid
        self.n = 0

    @property
    def active(self):
        return self.starter if self.n < self.after else self.irt

    def predict(self, item):
        return self.active.predict(item)

    def observe(self, item, correct, weight=1.0):
        if not weight:
            return
        self.irt.observe(item, correct, weight)
        if self.n < self.after:
            self.starter.observe(item, correct, weight)
        self.n += 1
        if self.project_grid and self.n == self.after:
            self.irt.theta, self.irt.variance = self.starter.moments()
