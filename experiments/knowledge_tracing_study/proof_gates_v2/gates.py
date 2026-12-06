"""Proof gates. Each gate exposes ``name`` and ``decide(responses) -> Decision``.

Gates only read eligible responses (see ``contracts.eligible``). They are given
the full prefix so far and report the status at that point. ``run_gate`` is the
harness: it feeds prefixes one response at a time and stops at the first
non-CONTINUE status or when the eligible budget ``n_max`` is spent.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Sequence

import numpy as np

from .contracts import ProofItem, ProofResponse, eligible
from .difficulty import b_seed, guess_floor

Status = Literal["CERTIFY", "CONTINUE", "DEFER"]

LOGIT_08 = math.log(0.8 / 0.2)  # logit(0.8) = log 4, about 1.386

# 3-node Gauss-Hermite rule for the item-difficulty uncertainty.
GH_Z = np.array([-math.sqrt(3.0), 0.0, math.sqrt(3.0)])
GH_W = np.array([1.0 / 6.0, 2.0 / 3.0, 1.0 / 6.0])

GRID = np.linspace(-4.0, 4.0, 41)
_P_CLIP = 1e-12


@dataclass(frozen=True)
class Decision:
    status: Status
    n_used: int
    score: float | None
    reason: str


def _sigmoid(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    pos = x >= 0
    out[pos] = 1.0 / (1.0 + np.exp(-x[pos]))
    ex = np.exp(x[~pos])
    out[~pos] = ex / (1.0 + ex)
    return out


def _p_correct(theta, item: ProofItem, b_sd: float, slope: float, guess: bool) -> np.ndarray:
    """P(correct | theta) with b integrated over N(b_seed, b_sd^2) by Gauss-Hermite,
    optionally lifted by the guessing floor."""
    theta = np.asarray(theta, dtype=float)[..., None]
    b_nodes = b_seed(item.difficulty, slope) + GH_Z * b_sd
    p = (GH_W * _sigmoid(theta - b_nodes)).sum(axis=-1)
    if guess:
        c = guess_floor(item)
        p = c + (1.0 - c) * p
    return p


def _log_lik(y: bool, p: np.ndarray) -> np.ndarray:
    p = np.clip(p, _P_CLIP, 1.0 - _P_CLIP)
    return np.log(p) if y else np.log1p(-p)


def _eligible_only(responses: Sequence[ProofResponse]) -> list[ProofResponse]:
    return [r for r in responses if eligible(r)]


def structural_floor(responses: Sequence[ProofResponse], min_passes: int = 2, min_families: int = 2) -> bool:
    """Structural floor: enough passes, from enough families, and the latest
    eligible response is a pass. Expects eligible responses only."""
    if not responses or not responses[-1].correct:
        return False
    passes = [r for r in responses if r.correct]
    return len(passes) >= min_passes and len({r.item.family for r in passes}) >= min_families


def posterior_distribution(
    responses: Sequence[ProofResponse],
    prior_sd: float = 1.5,
    b_sd: float = 0.8,
    slope: float = 0.35,
    guess: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Grid and normalised posterior over theta, prior N(0, prior_sd^2)."""
    prior = np.exp(-0.5 * (GRID / prior_sd) ** 2)
    prior /= prior.sum()
    loglik = np.zeros_like(GRID)
    for r in _eligible_only(responses):
        p = _p_correct(GRID, r.item, b_sd, slope, guess)
        loglik += _log_lik(r.correct, p)
    post = prior * np.exp(loglik - loglik.max())
    post /= post.sum()
    return GRID, post


def posterior_p_above(
    responses: Sequence[ProofResponse],
    prior_sd: float = 1.5,
    b_sd: float = 0.8,
    slope: float = 0.35,
    theta_cut: float = LOGIT_08,
    guess: bool = False,
) -> float:
    """Posterior mass at grid points theta >= theta_cut (at-or-above)."""
    grid, post = posterior_distribution(responses, prior_sd, b_sd, slope, guess)
    return float(post[grid >= theta_cut].sum())


def run_gate(gate, responses: Sequence[ProofResponse], n_max: int | None = None) -> Decision:
    """Harness. Feed prefixes to ``gate.decide`` after each response; stop at the
    first non-CONTINUE, or DEFER 'budget' once ``n_max`` eligible responses are
    used. ``n_max`` defaults to ``gate.n_max`` when the gate has one, else 8."""
    if n_max is None:
        n_max = getattr(gate, "n_max", 8)
    n_eligible = 0
    for i, r in enumerate(responses):
        if not eligible(r):
            continue
        n_eligible += 1
        d = gate.decide(responses[: i + 1])
        if d.status != "CONTINUE":
            return d
        if n_eligible >= n_max:
            return Decision("DEFER", n_eligible, d.score, "budget")
    return Decision("DEFER", n_eligible, None, "stream_ended")


class StructuralGate:
    """M01: k passes in the last n eligible responses (a sliding window)."""

    def __init__(
        self,
        k: int,
        n: int,
        require_distinct_families: bool = True,
        n_max: int = 8,
        name: str | None = None,
    ):
        if not 1 <= k <= n:
            raise ValueError("need 1 <= k <= n")
        self.k = k
        self.n = n
        self.require_distinct_families = require_distinct_families
        self.n_max = n_max
        self.name = name or f"M01-{k}of{n}"

    def decide(self, responses: Sequence[ProofResponse]) -> Decision:
        E = _eligible_only(responses)
        if not E:
            return Decision("CONTINUE", 0, None, "no_eligible")
        window = E[-self.n:]
        passes = [r for r in window if r.correct]
        n_pass = len(passes)
        score = n_pass / len(window)
        if self.require_distinct_families:
            keys = {r.item.family for r in passes}
        else:
            keys = {r.item.item_id for r in passes}
        if n_pass >= self.k and len(keys) >= min(self.k, 2) and E[-1].correct:
            return Decision("CERTIFY", len(E), score, "k_of_n_met")
        fails = len(window) - n_pass
        remaining = self.n_max - len(E)
        # Simple early-stop heuristic: too many fails in the window and too little
        # budget left to get k passes. Heuristic, not a proof of impossibility.
        if fails > self.n - self.k and remaining < self.k:
            return Decision("DEFER", len(E), score, "impossible_within_budget")
        return Decision("CONTINUE", len(E), score, "pending")


M01_2of2 = StructuralGate(2, 2, name="M01_2of2")
M01_3of3 = StructuralGate(3, 3, name="M01_3of3")
M01_3of4 = StructuralGate(3, 4, name="M01_3of4")
M01_3of3_items = StructuralGate(3, 3, require_distinct_families=False, name="M01_3of3_items")


class BayesGrid1PL:
    """M03: posterior mass above theta_cut, plus the structural floor."""

    name = "M03"

    def __init__(
        self,
        tau: float,
        prior_sd: float = 1.5,
        b_sd: float = 0.8,
        slope: float = 0.35,
        theta_cut: float = LOGIT_08,
        guess: bool = False,
        floor_families: int = 2,
    ):
        self.tau = tau
        self.prior_sd = prior_sd
        self.b_sd = b_sd
        self.slope = slope
        self.theta_cut = theta_cut
        self.guess = guess
        self.floor_families = floor_families

    def p_above(self, responses: Sequence[ProofResponse]) -> float:
        return posterior_p_above(
            responses, self.prior_sd, self.b_sd, self.slope, self.theta_cut, self.guess
        )

    def decide(self, responses: Sequence[ProofResponse]) -> Decision:
        E = _eligible_only(responses)
        if not E:
            return Decision("CONTINUE", 0, None, "no_eligible")
        p_above = self.p_above(E)
        floor = structural_floor(E, self.floor_families, self.floor_families)
        if p_above >= self.tau and floor:
            return Decision("CERTIFY", len(E), p_above, "p_above_and_floor")
        if len(E) >= 3 and p_above <= 1.0 - self.tau:
            return Decision("DEFER", len(E), p_above, "confident_nonmaster")
        return Decision("CONTINUE", len(E), p_above, "pending")


class SPRT1PL:
    """M08: Wald SPRT on the 1PL log-likelihood ratio between theta0 and theta1."""

    name = "M08"

    def __init__(
        self,
        theta0: float = LOGIT_08 - 1.0,
        theta1: float = LOGIT_08 + 0.5,
        alpha: float = 0.05,
        beta: float = 0.2,
        slope: float = 0.35,
        b_sd: float = 0.0,
        guess: bool = False,
        floor_families: int = 2,
    ):
        self.theta0 = theta0
        self.theta1 = theta1
        self.alpha = alpha
        self.beta = beta
        self.slope = slope
        self.b_sd = b_sd
        self.guess = guess
        self.floor_families = floor_families
        self.A = math.log((1.0 - beta) / alpha)
        self.B = math.log(beta / (1.0 - alpha))

    def llr(self, responses: Sequence[ProofResponse]) -> float:
        total = 0.0
        thetas = np.array([self.theta0, self.theta1])
        for r in _eligible_only(responses):
            p = _p_correct(thetas, r.item, self.b_sd, self.slope, self.guess)
            ll = _log_lik(r.correct, p)
            total += float(ll[1] - ll[0])
        return total

    def decide(self, responses: Sequence[ProofResponse]) -> Decision:
        E = _eligible_only(responses)
        if not E:
            return Decision("CONTINUE", 0, None, "no_eligible")
        llr = self.llr(E)
        floor = structural_floor(E, self.floor_families, self.floor_families)
        if llr >= self.A and floor:
            return Decision("CERTIFY", len(E), llr, "sprt_accept_and_floor")
        if llr <= self.B:
            return Decision("DEFER", len(E), llr, "sprt_reject")
        return Decision("CONTINUE", len(E), llr, "pending")


class ProofOnlyElo:
    """elo-proof: proof-only Elo from theta=0, certify at threshold plus the floor."""

    name = "elo-proof"

    def __init__(self, k: float = 0.4, threshold: float = 1.5):
        self.k = k
        self.threshold = threshold

    def rating(self, responses: Sequence[ProofResponse]) -> float:
        theta = 0.0
        for r in _eligible_only(responses):
            p = float(_sigmoid(np.array(theta - b_seed(r.item.difficulty))))
            theta += self.k * ((1.0 if r.correct else 0.0) - p)
        return theta

    def decide(self, responses: Sequence[ProofResponse]) -> Decision:
        E = _eligible_only(responses)
        if not E:
            return Decision("CONTINUE", 0, None, "no_eligible")
        theta = self.rating(E)
        if theta >= self.threshold and structural_floor(E):
            return Decision("CERTIFY", len(E), theta, "elo_bar_and_floor")
        return Decision("CONTINUE", len(E), theta, "pending")
