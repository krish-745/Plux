"""Learner models: pooled LKT (the opener), 1PL IRT with a learner prior (takes over when ready), and the learner-wide
state both use. Pure functions on plain dataclasses, so the database layer and the simulator share them.

Sources: experiments/knowledge_tracing_study/xes3g5m_coldstart/models.py (benchmark: LKT features, LearnerState,
learner-prior 1PL); experiments/prototype_2/belief.py (Laplace update, probit variance correction).
Guess floor c comes from items.guess_floor; p = c + (1 - c) * sigmoid(.) everywhere.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .config import LoopConfig

LKT_FEATURES = ("intercept", "b", "log1p_skill_wins", "log1p_skill_fails", "skill_trace", "log1p_learner_wins",
                "log1p_learner_fails", "learner_trace", "first_on_skill")
DEFAULT_LKT_PATH = Path(__file__).parent / "data" / "lkt_weights.json"


def sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


def load_lkt_weights(path: Path = DEFAULT_LKT_PATH) -> tuple[float, ...]:
    w = json.loads(path.read_text())["weights"]
    if len(w) != len(LKT_FEATURES):
        raise ValueError(f"{path}: expected {len(LKT_FEATURES)} LKT weights, got {len(w)}")
    return tuple(float(v) for v in w)


@dataclass
class LearnerGlobal:
    """Across all skills: first-try counts, a recency trace, and an Elo ability on calibrated difficulty."""

    wins: float = 0.0
    fails: float = 0.0
    trace: float = 0.0
    n: int = 0
    theta: float = 0.0

    def observe(self, y: int, b: float, c: float, cfg: LoopConfig) -> None:
        p = c + (1 - c) * sigmoid(self.theta - b)
        self.theta += max(cfg.learner_k_floor, 1 / math.sqrt(self.n + 1)) * (y - p)
        self.wins += y
        self.fails += 1 - y
        self.trace = 0.9 * self.trace + (2 * y - 1)
        self.n += 1


@dataclass
class SkillModel:
    """Per (learner, skill): LKT counts and the IRT belief. Both are updated on every first try, whichever is in
    charge, so IRT is always ready to take over and its predictions can be compared with LKT's every night."""

    wins: float = 0.0
    fails: float = 0.0
    trace: float = 0.0
    n: int = 0
    theta: float = 0.0
    var: float = 1.0
    started: bool = False

    def start(self, g: LearnerGlobal, cfg: LoopConfig) -> None:
        if not self.started:
            self.theta, self.var, self.started = cfg.irt_learner_prior_shrink * g.theta, cfg.irt_var0, True

    # ---- LKT
    def lkt_features(self, g: LearnerGlobal, b: float) -> list[float]:
        return [1.0, b, math.log1p(self.wins), math.log1p(self.fails), self.trace,
                math.log1p(g.wins), math.log1p(g.fails), g.trace, 1.0 if self.n == 0 else 0.0]

    def p_lkt(self, g: LearnerGlobal, b: float, c: float, weights) -> float:
        z = sum(x * w for x, w in zip(self.lkt_features(g, b), weights, strict=False))
        return c + (1 - c) * sigmoid(z)

    # ---- IRT
    def p_irt(self, b: float, c: float) -> float:
        z = (self.theta - b) / math.sqrt(1 + math.pi * self.var / 8)
        return c + (1 - c) * sigmoid(z)

    def info(self, b: float, c: float) -> float:
        q = sigmoid(self.theta - b)
        p = c + (1 - c) * q
        return ((1 - c) * q * (1 - q)) ** 2 / max(p * (1 - p), 1e-12)

    def observe(self, y: int, w: float, b: float, c: float, cfg: LoopConfig) -> None:
        """One first try. y is 0/1, w the IRT evidence weight (hints and reveals lower it)."""
        self.wins += y
        self.fails += 1 - y
        self.trace = 0.7 * self.trace + (2 * y - 1)
        self.n += 1
        if w <= 0:
            return
        var0 = min(cfg.irt_var0, self.var + cfg.irt_process_noise)
        theta = self.theta
        for _ in range(cfg.irt_newton_steps):  # Laplace: MAP of prior N(self.theta, var0) times the weighted answer
            q = sigmoid(theta - b)
            p = min(max(c + (1 - c) * q, 1e-9), 1 - 1e-9)
            r = (1 - c) * q * (1 - q)
            grad = w * (y - p) * r / (p * (1 - p)) - (theta - self.theta) / var0
            info = w * r * r / (p * (1 - p)) + 1 / var0
            theta += max(-cfg.irt_max_step, min(cfg.irt_max_step, grad / info))
        q = sigmoid(theta - b)
        p = min(max(c + (1 - c) * q, 1e-9), 1 - 1e-9)
        r = (1 - c) * q * (1 - q)
        self.theta, self.var = theta, 1 / (1 / var0 + w * r * r / (p * (1 - p)))

    def to_dict(self) -> dict:
        return asdict(self)


def irt_weight(hints_before_first: int, revealed: bool, cfg: LoopConfig) -> float:
    w = cfg.irt_hint_factor ** max(0, hints_before_first)
    return w * cfg.irt_reveal_weight if revealed else w


@dataclass
class LktFitResult:
    weights: tuple[float, ...]
    held_out_logloss: float
    current_logloss: float
    adopt: bool
    n_fit: int
    n_held_out: int
    meta: dict = field(default_factory=dict)


def fit_lkt(x: list[list[float]], y: list[float], c: list[float], penalty: float = 1.0, iters: int = 100):
    """Floor-aware Bernoulli MAP (Newton with backtracking). Same objective as the XES3G5M benchmark fit."""
    import numpy as np

    x, y, c = np.asarray(x, float), np.asarray(y, float), np.asarray(c, float)
    d = x.shape[1]
    reg = np.array([0.01] + [penalty] * (d - 1))
    beta = np.zeros(d)

    def obj(bv):
        q = 1 / (1 + np.exp(-np.clip(x @ bv, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-9, 1 - 1e-9)
        return float(-np.sum(y * np.log(p) + (1 - y) * np.log1p(-p)) + 0.5 * np.sum(reg * bv * bv))

    old = obj(beta)
    for _ in range(iters):
        q = 1 / (1 + np.exp(-np.clip(x @ beta, -35, 35)))
        p = np.clip(c + (1 - c) * q, 1e-9, 1 - 1e-9)
        r = (1 - c) * q * (1 - q)
        grad = x.T @ ((p - y) * r / (p * (1 - p))) + reg * beta
        h = (x * (r * r / (p * (1 - p)))[:, None]).T @ x + np.diag(reg)
        step = np.linalg.solve(h, grad)
        t, new, cand = 1.0, old, beta
        for _ in range(30):
            cand = beta - t * step
            new = obj(cand)
            if new <= old:
                break
            t *= 0.5
        done = abs(old - new) < 1e-9 * max(1.0, abs(old))
        beta, old = cand, new
        if done:
            break
    return tuple(float(v) for v in beta)


def logloss(x, y, c, weights) -> float:
    import numpy as np

    x, y, c = np.asarray(x, float), np.asarray(y, float), np.asarray(c, float)
    q = 1 / (1 + np.exp(-np.clip(x @ np.asarray(weights), -35, 35)))
    p = np.clip(c + (1 - c) * q, 1e-9, 1 - 1e-9)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log1p(-p)))
