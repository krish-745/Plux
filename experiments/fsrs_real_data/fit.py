"""Scoring and fitting (README.md sections 4-5).

The fit mirrors engine/fsrs.py fit_pooled: coordinate descent in steps of 50%, 25% and 10%, each weight kept
within bounds, and a Gaussian prior (sd 0.7 on the log of weight / default, counted in total nats) pulling
weights back towards their defaults. The difference from the engine: the guessing floor here is 1 / number of
options per question instead of a fixed 0.25. A weight whose default is 0 moves in additive steps instead.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

from engine.fsrs import BOUNDS as ENGINE_BOUNDS
from engine.fsrs import FIT_IDX as ENGINE_FIT_IDX

from .data import Batch, p_correct
from .models import W6_DEFAULT, W7_DEFAULT

EPS = 1e-4

# FSRS-6 "product" fit: exactly the engine's nightly set and bounds.
FIT6_PRODUCT = tuple(ENGINE_FIT_IDX)
# FSRS-6 every weight the data can move (no Easy grade: 3 and 16 unused; 19 only with same-day answers).
FIT6_ALL = (0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 20)
FIT6_ALL_SAMEDAY = FIT6_ALL + (19,)
# FSRS-7 every weight except the Easy-only ones (3 initial Easy S, 14 and 22 Easy bonuses).
FIT7_ALL = tuple(i for i in range(34) if i not in (3, 14, 22))

BOUNDS6 = dict(ENGINE_BOUNDS)
BOUNDS7 = {8: (0.0, 1.5), 29: (0.0, 1.5), 23: (0.01, 0.95), 24: (0.01, 0.95), 25: (0.5, 0.99), 26: (0.5, 0.99)}


def scored(R: np.ndarray, b: Batch) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(p, y, row index) for every target, where p is the chance of a right answer."""
    m = b.target
    rows = np.nonzero(m)[0]
    rec = np.clip(np.nan_to_num(R[m], nan=0.5), 0.0, 1.0)
    return np.clip(p_correct(rec, b.guess[m]), EPS, 1 - EPS), b.y[m], rows


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _bound(i: int, v: float, base: Sequence[float], bounds: dict) -> float:
    if i in bounds:
        lo, hi = bounds[i]
    elif base[i] > 0:
        lo, hi = base[i] * 0.25, base[i] * 4
    else:
        lo, hi = 0.0, 1.5
    return min(max(v, lo), hi)


def fit(
    recall_fn: Callable[[Sequence[float], Batch], np.ndarray],
    b: Batch,
    base: Sequence[float],
    idx: Sequence[int],
    bounds: dict,
    prior_sd: float = 0.7,
    steps=(0.5, 0.25, 0.1),
    max_rounds: int = 30,
) -> dict:
    n = int(b.target.sum())

    def reg(ws):
        tot = 0.0
        for i in idx:
            tot += (math.log(ws[i] / base[i]) if base[i] > 0 else ws[i] - base[i]) ** 2
        return tot / (2 * prior_sd**2 * n)

    def obj(ws):
        p, y, _ = scored(recall_fn(ws, b), b)
        v = log_loss(p, y) + reg(ws)
        return v if math.isfinite(v) else float("inf")

    w = list(base)
    best = obj(w)
    evals = 1
    for step in steps:
        for _ in range(max_rounds):
            improved = False
            for i in idx:
                moves = (w[i] * (1 + step), w[i] / (1 + step)) if base[i] > 0 else (w[i] + step, w[i] - step)
                for v in moves:
                    cand = list(w)
                    cand[i] = _bound(i, v, base, bounds)
                    if cand[i] == w[i]:
                        continue
                    o = obj(cand)
                    evals += 1
                    if o < best - 1e-9:
                        w, best, improved = cand, o, True
            if not improved:
                break
    edge = [
        i
        for i in idx
        if _bound(i, w[i] * 1.0001 + 1e-9, base, bounds) == w[i]
        or _bound(i, w[i] * 0.9999 - 1e-9, base, bounds) == w[i]
    ]
    return {"weights": [float(x) for x in w], "objective": best, "evals": evals, "n_targets": n, "at_bound": edge}


__all__ = ["fit", "scored", "log_loss", "W6_DEFAULT", "W7_DEFAULT"]
