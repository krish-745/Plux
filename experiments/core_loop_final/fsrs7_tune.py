"""FSRS-7 auto-tuner: fits the 34 weights to Funda's own review logs, nightly, and adopts them only behind guards.

Method (the one tested on DBE-KT22, FSRS7_REPORT.md):
- Every card's full history is replayed, same-day answers included. A prediction is scored only at a *review*: the
  first answer on a later calendar day than the card's previous answer. Score: log loss of
  p(right) = 0.25 + 0.70 * recall (a 4-option guess floor and a 0.05 slip, as before).
- Coordinate descent over every weight our grades can move (all but the Easy-only 3, 14, 22), steps 50%, 25%, 10%,
  inside the official FSRS-7 bounds, with a Gaussian prior (sd 0.7 on log weight / default, in total nats) pulling
  towards the FSRS-7 defaults so a few hundred reviews cannot throw a weight to its bound.
- Learners are split by a hash of their id: 75% fit, 25% held out. Nothing a learner did is in both halves.

Guards, on held-out learners; each must pass or the current weights stay:
1. enough data: >= cfg.fsrs_min_reviews reviews in total;
2. better than the weights live now, by cfg.fsrs_margin nats per review (so a new version is a real improvement,
   not noise, and versions do not churn night to night);
3. it still forgets: a card proven once must have predicted recall at 30 days at least cfg.fsrs_min_forgetting below
   recall at 1 day. On DBE-KT22 the fit pushed the curve flat (its weights hit their bounds); weights like that would
   schedule reviews as if students never forget.

Reported, not a guard: whether the fit beats a flat guess (the fit half's pass rate). If it does not, the model is
not learning much from histories, which is worth knowing, but refusing would keep weights that are worse still
(guard 2 already says the fit beats them). On DBE-KT22 standard FSRS-7 lost to the flat guess; the fit beat it.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from datetime import datetime

from .fsrs7 import BOUNDS, DEFAULT_WEIGHTS, GOOD, N_WEIGHTS, ORDER, clip, recall_at, start

FIT_IDX = tuple(i for i in range(N_WEIGHTS) if i not in (3, 14, 22))  # 3, 14, 22 only matter for Easy
GUESS, SLIP, EPS = 0.25, 0.05, 1e-4


def held_out(learner_id: str, share: float) -> bool:
    return int(hashlib.sha256(learner_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF < share


# ------------------------------------------------------------------------------------------ batch (numpy)


class Batch:
    """Cards padded into arrays: grades, gap in days before each answer, which answers are reviews, pass/fail."""

    def __init__(self, cards: Sequence[Sequence[tuple[datetime, int]]]):
        import numpy as np

        cards = [c for c in cards if len(c) >= 2]
        n, L = len(cards), max((len(c) for c in cards), default=0)
        self.grades = np.full((n, L), GOOD, dtype=np.int64)
        self.t = np.zeros((n, L))
        self.active = np.zeros((n, L), dtype=bool)
        self.target = np.zeros((n, L), dtype=bool)
        for i, c in enumerate(cards):
            for j, (at, g) in enumerate(c):
                self.grades[i, j], self.active[i, j] = g, True
                if j:
                    self.t[i, j] = max(0.0, (at - c[j - 1][0]).total_seconds() / 86400)
                    self.target[i, j] = at.date() != c[j - 1][0].date()
        self.y = (self.grades >= 2).astype(float)
        self.n_reviews = int(self.target.sum())


def batch_recall(weights: Sequence[float], b: Batch):
    """Recall before every answer, all cards at once; the same maths as fsrs7.py step (tested to agree)."""
    import numpy as np

    w = np.asarray(clip(weights))
    n, L = b.grades.shape
    R = np.full((n, L), np.nan)
    if n == 0:
        return R
    cs = lambda x: np.clip(x, 1e-4, 36500.0)  # noqa: E731
    cd = lambda x: np.clip(x, 1.0, 10.0)  # noqa: E731
    raw_d0 = lambda g: w[4] - np.exp(w[5] * (g - 1)) + 1  # noqa: E731

    def fast_curve(t, sf):
        dec = -np.clip(w[23] * sf ** (w[33] - 0.3), 0.01, 0.95)
        return (1 + (np.exp(np.minimum(60.0, np.log(w[25]) / dec)) - 1) / sf * t) ** dec

    def after(base, s, d, r, g):
        post = np.minimum(s, w[base + 3] * ((s + 1) ** w[base + 4] - 1) * np.exp((1 - r) * w[base + 5]))
        hard = np.where(g == 2, w[base + 6], 1.0) * np.where(g == 4, w[base + 7], 1.0)
        inc = 1 + np.exp(w[base] - 1.5) * (11 - d) * s ** (-w[base + 1]) * (np.exp((1 - r) * w[base + 2]) - 1) * hard
        return cs(np.where(g == 1, post, np.maximum(post, s * inc)))

    g0 = b.grades[:, 0]
    s, sf, d = cs(w[g0 - 1]), cs(0.8 * w[g0 - 1]), cd(raw_d0(g0))
    d_easy = raw_d0(4)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for j in range(1, L):
            a = b.active[:, j]
            if not a.any():
                break
            g, t = b.grades[:, j], b.t[:, j]
            r1 = fast_curve(t, sf)
            dec2 = -np.clip(w[24], 0.01, 0.95)
            r2 = (1 + (w[26] ** (1 / dec2) - 1) * np.exp((d - 5) * (w[32] - 0.3)) / s * t) ** dec2
            w1, w2 = w[27] * sf ** (-w[29]), w[28] * s ** w[30] * np.exp((d - 5) * (w[31] - 0.5))
            r = ((w1 * r1 + w2 * r2) / (w1 + w2)) * (1 - 2e-5) + 1e-5
            R[:, j] = np.where(a, r, np.nan)
            slow = after(7, s, d, r, g)
            fast = after(15, sf, d, r1, g)
            fast = np.where(g == 1, np.minimum(fast, 0.8 * slow), fast)
            step = -w[6] * (g - 3)
            step = np.where(g == 1, step * (r + 0.1), step)
            d_new = cd(0.01 * d_easy + 0.99 * (d + step * (10 - d) / 9))
            s, sf, d = np.where(a, slow, s), np.where(a, fast, sf), np.where(a, d_new, d)
    return R


def log_loss(weights: Sequence[float], b: Batch) -> float:
    import numpy as np

    if b.n_reviews == 0:
        return float("inf")
    rec = np.nan_to_num(batch_recall(weights, b)[b.target], nan=0.5)
    p = np.clip(GUESS + (1 - GUESS - SLIP) * rec, EPS, 1 - EPS)
    y = b.y[b.target]
    v = float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    return v if math.isfinite(v) else float("inf")


def flat_log_loss(rate: float, b: Batch) -> float:
    import numpy as np

    if b.n_reviews == 0:
        return float("inf")
    p, y = min(max(rate, EPS), 1 - EPS), b.y[b.target]
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


# ---------------------------------------------------------------------------------------------------- fit


def _bounded(i: int, v: float) -> float:
    lo, hi = BOUNDS[i]
    return min(max(v, lo), hi)


def fit(b: Batch, start_w: Sequence[float] = DEFAULT_WEIGHTS, prior: Sequence[float] = DEFAULT_WEIGHTS,
        prior_sd: float = 0.7, steps=(0.5, 0.25, 0.1), max_rounds: int = 30) -> dict:
    """Coordinate descent with a prior towards `prior` (log ratio; additive where the prior weight is 0)."""
    n = max(1, b.n_reviews)

    def reg(ws):
        tot = sum((math.log(ws[i] / prior[i]) if prior[i] > 0 and ws[i] > 0 else ws[i] - prior[i]) ** 2
                  for i in FIT_IDX)
        return tot / (2 * prior_sd**2 * n)

    def obj(ws):
        return log_loss(ws, b) + reg(ws)

    w = list(clip(start_w))
    best, evals = obj(w), 1
    for size in steps:
        for _ in range(max_rounds):
            improved = False
            for i in FIT_IDX:
                moves = (w[i] * (1 + size), w[i] / (1 + size)) if w[i] > 0 else (w[i] + size, w[i] - size)
                for v in moves:
                    cand = list(w)
                    cand[i] = _bounded(i, v)
                    for a, c in ORDER:
                        cand[c] = max(cand[c], cand[a])
                    if cand == w:
                        continue
                    o = obj(cand)
                    evals += 1
                    if o < best - 1e-9:
                        w, best, improved = cand, o, True
            if not improved:
                break
    edge = [i for i in FIT_IDX if abs(w[i] - BOUNDS[i][0]) < 1e-12 or abs(w[i] - BOUNDS[i][1]) < 1e-12]
    return {"weights": tuple(w), "objective": best, "evals": evals, "at_bound": edge}


def forgetting(weights: Sequence[float]) -> float:
    """Recall 1 day after a single Good minus recall 30 days after it: how much this card forgets in a month."""
    w = clip(weights)
    st = start(w, GOOD)
    return recall_at(w, 1.0, *st) - recall_at(w, 30.0, *st)


def tune(cards: Sequence[tuple[str, Sequence[tuple[datetime, int]]]], current: Sequence[float], *,
         min_reviews: int = 1000, held_out_share: float = 0.25, margin: float = 0.002,
         min_forgetting: float = 0.05, steps=(0.5, 0.25, 0.1)) -> dict:
    """cards: (learner_id, [(time, grade), ...]). Returns {"adopt": bool, "weights", "checks", ...}."""
    fit_cards = [h for lid, h in cards if not held_out(lid, held_out_share)]
    held_cards = [h for lid, h in cards if held_out(lid, held_out_share)]
    bf, bh = Batch(fit_cards), Batch(held_cards)
    n = bf.n_reviews + bh.n_reviews
    if n < min_reviews or bf.n_reviews == 0 or bh.n_reviews == 0:
        return {"adopt": False, "reason": f"{n} reviews < {min_reviews}" if n < min_reviews else "no held-out reviews",
                "reviews": n}
    res = fit(bf, start_w=current, steps=steps)
    rate = float(bf.y[bf.target].mean())
    held = {"fitted": log_loss(res["weights"], bh), "current": log_loss(current, bh), "flat": flat_log_loss(rate, bh)}
    forget = forgetting(res["weights"])
    checks = {"beats_current": held["fitted"] < held["current"] - margin, "still_forgets": forget >= min_forgetting}
    return {"adopt": all(checks.values()), "weights": res["weights"], "checks": checks, "held_out": held,
            "beats_flat": held["fitted"] < held["flat"] - margin,
            "forgetting_1d_minus_30d": forget, "at_bound": res["at_bound"], "reviews": n,
            "reviews_fit": bf.n_reviews, "reviews_held_out": bh.n_reviews, "evals": res["evals"]}
