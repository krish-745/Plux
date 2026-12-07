"""Learner model: 1PL IRT with a learner prior, per (learner, skill), and the learner-wide ability it starts from.
IRT predicts every first try and picks every question from a skill's first answer (IRT_REPORT.md: on DBE-KT22 it beat
the LKT opener this loop used to start with, and the LKT -> IRT switch never fired). Pure functions on plain
dataclasses, so the database layer and the simulator share them.

Sources: experiments/knowledge_tracing_study/xes3g5m_coldstart/models.py (benchmark: LearnerState, learner-prior 1PL);
experiments/prototype_2/belief.py (Laplace update, probit variance correction).
Guess floor c comes from items.guess_floor; p = c + (1 - c) * sigmoid(.) everywhere.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from .config import LoopConfig


def sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


@dataclass
class LearnerGlobal:
    """Across all skills: an Elo ability on calibrated difficulty (a new skill's IRT prior), plus first-try counts and
    a recency trace kept as plain statistics."""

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
    """Per (learner, skill): the IRT belief (theta, var), updated on every first try, plus first-try counts and a
    recency trace kept as plain statistics (saved skill state carries them)."""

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
