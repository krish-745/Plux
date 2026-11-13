"""Module 2: Beta-distribution maths with only the standard library."""

from __future__ import annotations

import math
from functools import lru_cache


def clip(x: float, lo: float = 0.01, hi: float = 0.99) -> float:
    return min(hi, max(lo, x))


def logit(p: float) -> float:
    p = clip(p, 1e-9, 1 - 1e-9)
    return math.log(p / (1.0 - p))


def sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def beta_logpdf(x: float, a: float, b: float) -> float:
    x = clip(x, 1e-9, 1 - 1e-9)
    return (a - 1) * math.log(x) + (b - 1) * math.log(1 - x) - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b))


def beta_pdf(x: float, a: float, b: float) -> float:
    return math.exp(beta_logpdf(x, a, b))


def _betacf(x: float, a: float, b: float, max_iter: int = 200, eps: float = 1e-12) -> float:
    """Continued fraction for the incomplete beta, modified Lentz's method."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(x: float, a: float, b: float) -> float:
    """Regularised incomplete beta I_x(a, b): the Beta(a, b) CDF at x."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    front = math.exp(ln_front)
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(x, a, b) / a
    return 1.0 - front * _betacf(1 - x, b, a) / b


@lru_cache(maxsize=1 << 20)  # the planner re-reads the same states many times a day; the answer is a pure function
def beta_ppf(q: float, a: float, b: float, steps: int = 30) -> float:
    """Inverse Beta CDF by bisection: the x where betainc(x, a, b) = q."""
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = (lo + hi) / 2
        if betainc(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
