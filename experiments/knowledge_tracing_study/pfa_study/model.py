"""Regularized pooled and skill-specific, guessing-aware PFA.

Predictions use log-counts available immediately before the current response.
Skill offsets and skill-specific count coefficients shrink towards the pooled
model. Unseen skills use pooled coefficients only.
"""

import math
from dataclasses import dataclass

import numpy as np


def features(successes, failures, difficulty):
    if successes < 0 or failures < 0 or not math.isfinite(difficulty):
        raise ValueError("counts must be nonnegative and difficulty finite")
    return np.array([1.0, difficulty, math.log1p(successes), math.log1p(failures)])


def design(rows, skill_index, specific):
    size = 4 + (3 * len(skill_index) if specific else 0)
    x = np.zeros((len(rows), size))
    for i, row in enumerate(rows):
        base = features(row["successes"], row["failures"], row["difficulty"])
        x[i, :4] = base
        skill = skill_index.get(row["skill"])
        if specific and skill is not None:
            x[i, 4 + 3 * skill : 7 + 3 * skill] = (1.0, base[2], base[3])
    return x


def predict_array(x, coef, guess):
    if not 0 <= guess < 1:
        raise ValueError("guessing floor must be in [0,1)")
    z = np.clip(x @ coef, -30, 30)
    return guess + (1 - guess) / (1 + np.exp(-z))


@dataclass(frozen=True)
class PFA:
    skills: tuple[str, ...]
    coefficients: tuple[float, ...]
    specific: bool
    guess: float
    iterations: int
    converged: bool
    gradient_norm: float

    def predict(self, skill, successes, failures, difficulty):
        row = {"skill": skill, "successes": successes, "failures": failures, "difficulty": difficulty}
        x = design([row], {s: i for i, s in enumerate(self.skills)}, self.specific)
        return float(predict_array(x, np.asarray(self.coefficients), self.guess)[0])


def fit(rows, *, specific=False, guess=0.0, penalty=0.01, skill_penalty=0.1, max_iter=1000, tolerance=1e-7):
    """Minimize floor-aware Bernoulli loss with backtracking and L2 shrinkage."""
    if not rows or not 0 <= guess < 1 or penalty <= 0 or skill_penalty <= 0 or max_iter < 1:
        raise ValueError("invalid training data or settings")
    if any(r["outcome"] not in (0, 1) for r in rows):
        raise ValueError("binary outcomes required")
    skills = tuple(sorted({r["skill"] for r in rows})) if specific else ()
    x = design(rows, {s: i for i, s in enumerate(skills)}, specific)
    y = np.array([r["outcome"] for r in rows], dtype=float)
    beta = np.zeros(x.shape[1])
    penalties = np.array([0.0001, penalty, penalty, penalty] + [skill_penalty] * (x.shape[1] - 4))

    def objective(b):
        p = np.clip(predict_array(x, b, guess), 1e-12, 1 - 1e-12)
        return float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p)) + 0.5 * np.sum(penalties * b * b))

    converged = False
    gradient_norm = float("inf")
    for iteration in range(1, max_iter + 1):  # noqa: B007 - retained as convergence diagnostic
        logits = np.clip(x @ beta, -30, 30)
        q = 1 / (1 + np.exp(-logits))
        p = np.clip(guess + (1 - guess) * q, 1e-12, 1 - 1e-12)
        grad = x.T @ ((p - y) * (1 - guess) * q * (1 - q) / (p * (1 - p))) / len(y) + penalties * beta
        gradient_norm = float(np.linalg.norm(grad))
        if gradient_norm < tolerance:
            converged = True
            break
        derivative = (1 - guess) * q * (1 - q)
        weights = derivative**2 / (p * (1 - p))
        information = (x.T * weights) @ x / len(y) + np.diag(penalties)
        direction = np.linalg.solve(information, grad)
        descent = float(grad @ direction)
        old, step = objective(beta), 1.0
        for _ in range(35):
            candidate = beta - step * direction
            if objective(candidate) <= old - 1e-4 * step * descent:
                break
            step *= 0.5
        beta = candidate
    return PFA(skills, tuple(float(x) for x in beta), specific, guess, iteration, converged, gradient_norm)
