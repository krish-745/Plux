"""The memory models under test, vectorised over cards so fitting is fast (README.md section 4).

Each `*_recall(w, batch)` returns predicted recall at every event (NaN at column 0 and padding). Only target
columns are scored. FSRS-6 is the same maths as engine/fsrs.py FsrsScheduler.replay (tests check they agree);
`same_day` adds py-fsrs's short-term rule (w17-w19) for answers on the same day. FSRS-7 is written from the
published formulas (awesome-fsrs wiki, "The Algorithm", FSRS-7 section), not copied from srs-benchmark, whose
licence could not be confirmed. The ladder comes straight from engine/review.py.
"""

from __future__ import annotations

import numpy as np

from engine.fsrs import DEFAULT_WEIGHTS as W6_DEFAULT
from engine.review import LADDER, Review

from .data import Batch

# FSRS-7 defaults: srs-benchmark models/fsrs_v7.py init_w, index order (0-3 initial S, 4-6 difficulty,
# 7-14 long-term stability, 15-22 short-term stability, 23-33 forgetting curve).
W7_DEFAULT = (
    0.1104,
    2.2395,
    3.9221,
    11.7841,
    6.1686,
    0.6457,
    3.6807,
    1.9795,
    0.0,
    1.3826,
    0.7024,
    0.5999,
    0.8146,
    0.6398,
    1.0,
    1.3207,
    0.6707,
    3.8668,
    0.4416,
    0.0934,
    1.8631,
    0.6162,
    1.0869,
    0.1567,
    0.0801,
    0.2421,
    0.9464,
    0.1433,
    0.7145,
    0.0,
    0.5667,
    0.3734,
    0.5333,
    0.3048,
)
S_MIN6, S_MIN7, S_MAX = 0.01, 0.001, 36500.0


def _d0(w, g):
    return np.clip(w[4] - np.exp(w[5] * (g - 1)) + 1, 1.0, 10.0)


def fsrs6_recall(w, b: Batch, same_day: bool = False) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    n, L = b.grades.shape
    decay = -w[20]
    factor = 0.9 ** (1 / decay) - 1
    g0 = b.grades[:, 0]
    s = np.maximum(S_MIN6, w[g0 - 1])
    d = _d0(w, g0)
    d4 = _d0(w, 4)
    R = np.full((n, L), np.nan)
    with np.errstate(over="ignore", invalid="ignore"):
        for j in range(1, L):
            a = b.active[:, j]
            if not a.any():
                break
            g, t = b.grades[:, j], np.maximum(b.t[:, j], 0.0)
            rec = (1 + factor * t / s) ** decay
            R[:, j] = np.where(a, rec, np.nan)
            hard = np.where(g == 2, w[15], 1.0)
            s_ok = s * (1 + np.exp(w[8]) * (11 - d) * s ** (-w[9]) * (np.exp((1 - rec) * w[10]) - 1) * hard)
            lapse = w[11] * d ** (-w[12]) * ((s + 1) ** w[13] - 1) * np.exp((1 - rec) * w[14])
            s_new = np.where(g >= 2, s_ok, np.minimum(lapse, s / np.exp(w[17] * w[18])))
            if same_day:
                s_short = s * np.exp(w[17] * (g - 3 + w[18])) * s ** (-w[19])
                s_short = np.where(g >= 2, np.maximum(s_short, s), s_short)
                s_new = np.where(b.same_day[:, j], s_short, s_new)
            d_new = d + (-w[6] * (g - 3)) * (10 - d) / 9
            d_new = np.clip(w[7] * d4 + (1 - w[7]) * d_new, 1.0, 10.0)
            s = np.where(a, np.maximum(S_MIN6, s_new), s)
            d = np.where(a, d_new, d)
    return R


def fsrs7_parts(w, t, sl, ss, d):
    """Recall blended from a short-term and a long-term forgetting curve. Returns (R, R_short)."""
    dsh = np.clip(w[23] * ss ** (w[33] - 0.3), 0.01, 0.95)
    fsh = np.exp(np.minimum(np.log(w[25]) / -dsh, 60.0)) - 1
    r1 = (1 + fsh * t / ss) ** (-dsh)
    dl = np.clip(w[24], 0.01, 0.95)
    fl = w[26] ** (-1 / dl) - 1
    r2 = (1 + fl * (t / sl) * np.exp((w[32] - 0.3) * (d - 5))) ** (-dl)
    w1 = w[27] * ss ** (-w[29])
    w2 = w[28] * sl ** w[30] * np.exp((w[31] - 0.5) * (d - 5))
    return (w1 * r1 + w2 * r2) / (w1 + w2), r1


def _s7_next(w, s, r, a, g, d):
    """Stability after a review; a=7 for the long-term state, a=15 for the short-term one."""
    hard = np.where(g == 2, w[a + 6], 1.0)
    sinc = 1 + np.exp(w[a] - 1.5) * (11 - d) * s ** (-w[a + 1]) * (np.exp((1 - r) * w[a + 2]) - 1) * hard
    fail = np.minimum(s, w[a + 3] * ((s + 1) ** w[a + 4] - 1) * np.exp((1 - r) * w[a + 5]))
    return np.where(g >= 2, np.maximum(fail, s * sinc), fail)


def fsrs7_recall(w, b: Batch) -> np.ndarray:
    """Same-day answers are modelled by FSRS-7 itself (fractional days); whether the batch holds them decides."""
    w = np.asarray(w, dtype=float)
    n, L = b.grades.shape
    g0 = b.grades[:, 0]
    sl = np.clip(w[g0 - 1], S_MIN7, S_MAX)
    ss = 0.8 * sl
    d = _d0(w, g0)
    d4 = _d0(w, 4)
    R = np.full((n, L), np.nan)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for j in range(1, L):
            a = b.active[:, j]
            if not a.any():
                break
            g, t = b.grades[:, j], np.maximum(b.t[:, j], 0.0)
            rec, r_short = fsrs7_parts(w, t, sl, ss, d)
            R[:, j] = np.where(a, rec, np.nan)
            sl_new = np.clip(_s7_next(w, sl, rec, 7, g, d), S_MIN7, S_MAX)
            ss_new = np.clip(_s7_next(w, ss, r_short, 15, g, d), S_MIN7, S_MAX)
            ss_new = np.where(g == 1, np.minimum(ss_new, 0.8 * sl_new), ss_new)
            delta = -w[6] * (g - 3)
            delta = np.where(g == 1, delta * (rec + 0.1), delta)
            d_new = np.clip(0.01 * d4 + 0.99 * (d + delta * (10 - d) / 9), 1.0, 10.0)
            sl, ss, d = np.where(a, sl_new, sl), np.where(a, ss_new, ss), np.where(a, d_new, d)
    return R


# ------------------------------------------------------------------------------------------ FSRS-7 reference
# A line-for-line port of kutyel/haskell-fsrs src/FSRS/Algorithm.hs (MIT), itself a transcription of the
# fsrs-rs FSRS-7 reference model (README.md section 13). Differences from fsrs7_recall above: recall is rescaled
# into [1e-5, 1 - 1e-5] and that rescaled value drives the slow trace and difficulty; difficulty reverts towards
# the *unclamped* initial difficulty for Easy; stability floor 1e-4; and the optimiser's clipper is applied
# (official bounds, then w0<=w1<=w2<=w3 and w25<=w26 by raising the larger index).
BOUNDS7_REF = (
    (1e-4, 50.0), (1e-4, 100.0), (1e-4, 100.0), (1e-4, 100.0),
    (1.0, 10.0), (0.001, 4.0), (0.1, 4.0),
    (0.0, 4.0), (0.0, 1.2), (0.3, 3.0), (0.01, 1.5), (0.1, 1.0), (0.0, 3.5), (0.0, 1.0), (1.0, 7.0),
    (0.0, 4.0), (0.0, 2.0), (0.5, 6.0), (0.001, 1.5), (0.001, 1.0), (0.0, 5.0), (0.0, 1.0), (1.0, 7.0),
    (0.01, 0.25), (0.01, 0.95), (0.2, 0.85), (0.5, 0.99), (0.01, 1.0), (0.1, 1.0), (0.0, 0.9), (0.1, 1.1),
    (0.0, 1.0), (0.0, 0.6), (0.0, 0.6),
)  # fmt: skip
ORDER7_REF = ((0, 1), (1, 2), (2, 3), (25, 26))
S_MIN7_REF, R_FLOOR = 1e-4, 1e-5


def clip7_ref(w) -> np.ndarray:
    """haskell-fsrs clampParameters: each weight into its bounds, then ordering restored by raising the larger."""
    w = np.clip(np.asarray(w, dtype=float), [lo for lo, _ in BOUNDS7_REF], [hi for _, hi in BOUNDS7_REF])
    for i, j in ORDER7_REF:
        w[j] = max(w[j], w[i])
    return w


def _ref_fast(w, t, sf):
    dec = -np.clip(w[23] * sf ** (w[33] - 0.3), 0.01, 0.95)
    rate = (np.exp(np.minimum(60.0, np.log(w[25]) / dec)) - 1) / sf
    return (1 + rate * t) ** dec


def _ref_recall(w, t, s, sf, d):
    s, sf, d = np.clip(s, S_MIN7_REF, S_MAX), np.clip(sf, S_MIN7_REF, S_MAX), np.clip(d, 1.0, 10.0)
    r1 = _ref_fast(w, t, sf)
    dec2 = -np.clip(w[24], 0.01, 0.95)
    rate2 = (w[26] ** (1 / dec2) - 1) * np.exp((d - 5) * (w[32] - 0.3)) / s
    r2 = (1 + rate2 * t) ** dec2
    w1 = w[27] * sf ** (-w[29])
    w2 = w[28] * s ** w[30] * np.exp((d - 5) * (w[31] - 0.5))
    return ((w1 * r1 + w2 * r2) / (w1 + w2)) * (1 - 2 * R_FLOOR) + R_FLOOR


def _ref_after(w, base, s, d, r, g):
    fail = w[base + 3] * ((s + 1) ** w[base + 4] - 1) * np.exp((1 - r) * w[base + 5])
    post = np.minimum(s, fail)
    hard = np.where(g == 2, w[base + 6], 1.0) * np.where(g == 4, w[base + 7], 1.0)
    inc = 1 + np.exp(w[base] - 1.5) * (11 - d) * s ** (-w[base + 1]) * (np.exp((1 - r) * w[base + 2]) - 1) * hard
    return np.clip(np.where(g == 1, post, np.maximum(post, s * inc)), S_MIN7_REF, S_MAX)


def _ref_start(w, g0):
    s0 = w[g0 - 1]
    return np.clip(s0, S_MIN7_REF, S_MAX), np.clip(0.8 * s0, S_MIN7_REF, S_MAX), np.clip(_ref_raw_d(w, g0), 1.0, 10.0)


def _ref_raw_d(w, g):
    return w[4] - np.exp(w[5] * (g - 1)) + 1


def _ref_step(w, t, g, s, sf, d):
    """One review: returns (recall before it, new slow S, new fast S, new D). Mirrors Algorithm.hs advance."""
    t = np.maximum(t, 0.0)
    r = _ref_recall(w, t, s, sf, d)
    dc = np.clip(d, 1.0, 10.0)
    slow = _ref_after(w, 7, np.clip(s, S_MIN7_REF, S_MAX), dc, r, g)
    sfc = np.clip(sf, S_MIN7_REF, S_MAX)
    fast = _ref_after(w, 15, sfc, dc, _ref_fast(w, t, sfc), g)
    fast = np.where(g == 1, np.minimum(fast, 0.8 * slow), fast)
    step = -w[6] * (g - 3)
    step = np.where(g == 1, step * (r + 0.1), step)
    d_new = np.clip(0.01 * _ref_raw_d(w, 4) + 0.99 * (dc + step * (10 - dc) / 9), 1.0, 10.0)
    return r, np.clip(slow, S_MIN7_REF, S_MAX), np.clip(fast, S_MIN7_REF, S_MAX), d_new


def fsrs7_ref_replay(w, reviews):
    """Final (S, D, S_fast) after [(days since previous, grade 1-4), ...]; weights used as given (no clipper)."""
    w = np.asarray(w, dtype=float)
    s, sf, d = _ref_start(w, reviews[0][1])
    for t, g in reviews[1:]:
        _, s, sf, d = _ref_step(w, t, g, s, sf, d)
    return float(s), float(d), float(sf)


def fsrs7_ref_recall(w, b: Batch) -> np.ndarray:
    w = clip7_ref(w)
    n, L = b.grades.shape
    s, sf, d = _ref_start(w, b.grades[:, 0])
    R = np.full((n, L), np.nan)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for j in range(1, L):
            a = b.active[:, j]
            if not a.any():
                break
            r, s2, sf2, d2 = _ref_step(w, b.t[:, j], b.grades[:, j], s, sf, d)
            R[:, j] = np.where(a, r, np.nan)
            s, sf, d = np.where(a, s2, s), np.where(a, sf2, sf), np.where(a, d2, d)
    return R


def ladder_recall(b: Batch) -> np.ndarray:
    """engine/review.py LADDER.level just before each event; the first answer is the proof, later days are reviews."""
    n, L = b.grades.shape
    R = np.full((n, L), np.nan)
    for i, h in enumerate(b.histories):
        revs = []
        for j, (at, g, ok) in enumerate(h):
            if j:
                R[i, j] = LADDER.level(revs, at)
            revs.append(Review(at, ok, "review" if j else "proof", g, f"e{j}"))
    return R


__all__ = [
    "W6_DEFAULT",
    "W7_DEFAULT",
    "BOUNDS7_REF",
    "clip7_ref",
    "fsrs6_recall",
    "fsrs7_recall",
    "fsrs7_ref_recall",
    "fsrs7_ref_replay",
    "_ref_recall",
    "ladder_recall",
]
