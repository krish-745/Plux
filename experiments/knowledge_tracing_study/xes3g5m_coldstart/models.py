"""Cold-start predictors for the XES3G5M benchmark.

Every model predicts before it sees the answer. Per-skill state is per (learner, kc); some models also keep
learner-wide state across all kcs, because a "new skill" for a known learner is the common cold start in Funda.

p = c + (1 - c) * sigmoid(.) throughout, with c the item's guess floor (1/options for MCQ, 0.02 open answer,
as core_loop/fastk.py).
"""

from __future__ import annotations

import math

import numpy as np

GRID = np.linspace(-4, 4, 41)


def sig(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


# ---------- per-skill state, shared by the logistic models ----------
class SkillCounts:
    __slots__ = ("w", "f", "trace", "n")

    def __init__(self):
        self.w = self.f = self.trace = 0.0
        self.n = 0

    def observe(self, y):
        self.w += y
        self.f += 1 - y
        self.trace = 0.7 * self.trace + (2 * y - 1)
        self.n += 1


# ---------- 1. item only (difficulty, typical learner) ----------
class ItemOnly:
    name = "item_only"

    def predict(self, s, b, c):
        return c + (1 - c) * sig(-b)

    def observe(self, s, b, c, y):
        pass


# ---------- 2. Fast-K Elo, exactly core_loop/fastk.py ----------
class FastK:
    name = "fastk"

    def __init__(self, learner_prior=False):
        self.learner_prior = learner_prior
        if learner_prior:
            self.name = "fastk_learner_prior"

    def new_skill(self, g):
        return [g.theta if (self.learner_prior and g is not None) else 0.0, 0]

    def predict(self, s, b, c):
        return c + (1 - c) * sig(s[0] - b)

    def observe(self, s, b, c, y):
        p = self.predict(s, b, c)
        s[0] += max(0.2, 1 / math.sqrt(s[1] + 1)) * (y - p)
        s[1] += 1


# ---------- 3. Laplace 1PL (Gaussian belief, one Newton step per answer) ----------
class Laplace1PL:
    name = "laplace_1pl"

    def __init__(self, var0=1.0, learner_prior=False, shrink=0.0):
        self.var0, self.learner_prior, self.shrink = var0, learner_prior, shrink
        if learner_prior:
            self.name = "laplace_1pl_learner_prior"

    def new_skill(self, g):
        mean = g.theta * self.shrink if (self.learner_prior and g is not None) else 0.0
        return [mean, self.var0]

    def predict(self, s, b, c):
        # probit-style variance correction, as prototype_2 p_right
        z = (s[0] - b) / math.sqrt(1 + math.pi * s[1] / 8)
        return c + (1 - c) * sig(z)

    def observe(self, s, b, c, y):
        q = sig(s[0] - b)
        p = c + (1 - c) * q
        p = min(max(p, 1e-6), 1 - 1e-6)
        grad = (y - p) * (1 - c) * q * (1 - q) / (p * (1 - p))
        info = ((1 - c) * q * (1 - q)) ** 2 / (p * (1 - p))
        prec = 1 / s[1] + info
        s[1] = 1 / prec
        s[0] += s[1] * grad


# ---------- 4. Grid 1PL (exact posterior on 41 points) ----------
class Grid1PL:
    name = "grid_1pl"

    def __init__(self, var0=1.0, learner_prior=False, shrink=0.0):
        self.var0, self.learner_prior, self.shrink = var0, learner_prior, shrink
        if learner_prior:
            self.name = "grid_1pl_learner_prior"

    def new_skill(self, g):
        mean = g.theta * self.shrink if (self.learner_prior and g is not None) else 0.0
        m = np.exp(-((GRID - mean) ** 2) / (2 * self.var0))
        return m / m.sum()

    def predict(self, s, b, c):
        return float(s @ (c + (1 - c) / (1 + np.exp(-(GRID - b)))))

    def observe(self, s, b, c, y):
        p = c + (1 - c) / (1 + np.exp(-(GRID - b)))
        s *= p if y else 1 - p
        s /= s.sum()


# ---------- 5. BKT with pooled fitted parameters ----------
class BKT:
    name = "bkt"

    def __init__(self, prior=0.5, learn=0.1, slip=0.1, guess=0.2):
        self.prior, self.learn, self.slip, self.guess = prior, learn, slip, guess

    def new_skill(self, g):
        return [self.prior]

    def predict(self, s, b, c):
        return s[0] * (1 - self.slip) + (1 - s[0]) * self.guess

    def observe(self, s, b, c, y):
        k = s[0]
        if y:
            num, den = k * (1 - self.slip), k * (1 - self.slip) + (1 - k) * self.guess
        else:
            num, den = k * self.slip, k * self.slip + (1 - k) * (1 - self.guess)
        k = num / den if den > 0 else k
        s[0] = k + (1 - k) * self.learn


# ---------- 6/7. PFA and LKT: pooled logistic with floor ----------
def pfa_features(sk: SkillCounts, g, b):
    return [1.0, b, math.log1p(sk.w), math.log1p(sk.f)]


def lkt_features(sk: SkillCounts, g, b):
    return [1.0, b, math.log1p(sk.w), math.log1p(sk.f), sk.trace,
            math.log1p(g.w), math.log1p(g.f), g.trace, 1.0 if sk.n == 0 else 0.0]


class Logistic:
    def __init__(self, name, featurize, coef):
        self.name, self.featurize, self.coef = name, featurize, np.asarray(coef)

    def new_skill(self, g):
        return SkillCounts()

    def predict_g(self, s, g, b, c):
        return c + (1 - c) * sig(float(np.dot(self.featurize(s, g, b), self.coef)))

    def observe(self, s, b, c, y):
        s.observe(y)


# ---------- learner-wide state ----------
class LearnerState:
    """Across all kcs: counts, a recency trace and an Elo-style ability on calibrated items."""

    __slots__ = ("w", "f", "trace", "n", "theta")

    def __init__(self):
        self.w = self.f = self.trace = self.theta = 0.0
        self.n = 0

    def observe(self, b, c, y):
        p = c + (1 - c) * sig(self.theta - b)
        self.theta += max(0.1, 1 / math.sqrt(self.n + 1)) * (y - p)
        self.w += y
        self.f += 1 - y
        self.trace = 0.9 * self.trace + (2 * y - 1)
        self.n += 1


def fit_logistic(x, y, c, penalty=1.0, iters=200):
    """Floor-aware Bernoulli MAP by Newton-ish gradient with backtracking (as predictors.fit_counts)."""
    x, y, c = np.asarray(x, float), np.asarray(y, float), np.asarray(c, float)
    d = x.shape[1]
    reg = np.array([0.01] + [penalty] * (d - 1))
    beta = np.zeros(d)

    def parts(bv):
        q = 1 / (1 + np.exp(-np.clip(x @ bv, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-9, 1 - 1e-9)
        return q, p

    def obj(bv):
        _, p = parts(bv)
        return float(-np.sum(y * np.log(p) + (1 - y) * np.log1p(-p)) + 0.5 * np.sum(reg * bv * bv))

    old = obj(beta)
    for _ in range(iters):
        q, p = parts(beta)
        r = (1 - c) * q * (1 - q)
        grad = x.T @ ((p - y) * r / (p * (1 - p))) + reg * beta
        h = (x * (r * r / (p * (1 - p)))[:, None]).T @ x + np.diag(reg)
        step = np.linalg.solve(h, grad)
        t = 1.0
        for _ in range(30):
            cand = beta - t * step
            new = obj(cand)
            if new <= old:
                break
            t *= 0.5
        if abs(old - new) < 1e-7 * max(1.0, abs(old)):
            beta = cand
            break
        beta, old = cand, new
    return beta
