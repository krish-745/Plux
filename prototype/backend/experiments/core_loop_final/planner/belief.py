"""The ability update (ARCHITECTURE.md 5.4): a weighted 3PL likelihood, one Laplace step per observation.

theta is the student's ability on a skill, var how unsure we are. One observation is (y, w) on a question (a, b, c):
y is 1 (right) or 0 (wrong), or a share in [0, 1] for a total score; w is how much it counts. Pure functions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from experiments.core_loop_final.planner.config import Config

EPS = 1e-9


def sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


def logit(p: float) -> float:
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def p_right(theta: float, a: float, b: float, c: float, var: float = 0.0) -> float:
    """3PL: the chance of a right answer, guessing included (with optional Gaussian marginalization)."""
    if var > 0.0:
        scale = 1.0 / math.sqrt(1.0 + (math.pi / 8.0) * a * a * var)
        return c + (1 - c) * sigmoid(a * scale * (theta - b))
    return c + (1 - c) * sigmoid(a * (theta - b))


def grad_info(theta: float, y: float, w: float, a: float, b: float, c: float) -> tuple[float, float]:
    """The weighted log-likelihood's slope in theta and its (expected) Fisher information."""
    L = sigmoid(a * (theta - b))
    P = c + (1 - c) * L
    denom = max(P * (1 - P), EPS)
    slope = (1 - c) * a * L * (1 - L)  # dP/dtheta
    return w * (y - P) * slope / denom, w * slope * slope / denom


@dataclass(frozen=True)
class Update:
    theta: float
    var: float
    p_before: float  # predicted chance of a right answer, before this answer


def update(theta: float, var_eff: float, y: float, w: float, a: float, b: float, c: float, cfg: Config) -> Update:
    """One observation. `var_eff` is the uncertainty with forgetting already added (memory.var_eff).

    Process noise goes on first (the student may have learned since the last answer). Then a fixed number of Newton
    steps on the log posterior, a Gaussian prior around the old theta times the weighted 3PL likelihood. With one step
    the new theta is exactly theta + var * grad. The new var is 1 / (1/var + info) read at the new theta (Laplace at the
    mode). The fixed step count keeps the result deterministic."""
    p_before = p_right(theta, a, b, c)
    v0 = min(cfg.var_max, var_eff + cfg.process_noise)
    if w <= 0:
        return Update(theta, v0, p_before)
    t = theta
    for _ in range(cfg.newton_steps):
        g, info = grad_info(t, y, w, a, b, c)
        g -= (t - theta) / v0
        h = 1.0 / v0 + info
        t += g / h
        t = min(max(t, theta - cfg.max_step), theta + cfg.max_step)
    _, info = grad_info(t, y, w, a, b, c)
    return Update(t, 1.0 / (1.0 / v0 + info), p_before)


def mastery(theta: float, var: float, b_ref: float, cfg: Config, recall: float = 1.0) -> tuple[float, float]:
    """(mean, cautious) chance of passing a typical question of this skill, without guessing. Cautious uses the
    lower edge of a 75% one-sided band on theta."""
    theta_eff = theta - cfg.forget_theta_beta * (1.0 - recall)
    if cfg.marginalize_var and var > 0.0:
        scale = 1.0 / math.sqrt(1.0 + (math.pi / 8.0) * (cfg.a_ref ** 2) * var)
        mean = sigmoid(cfg.a_ref * scale * (theta_eff - b_ref))
    else:
        mean = sigmoid(cfg.a_ref * (theta_eff - b_ref))
    low = sigmoid(cfg.a_ref * (theta_eff - cfg.lcb_z * math.sqrt(max(var, 0.0)) - b_ref))
    return mean, low
