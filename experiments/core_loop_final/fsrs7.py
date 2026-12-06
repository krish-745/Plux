"""FSRS-7: the memory model behind spaced reviews (replaces FSRS-6; why: FSRS7_REPORT.md).

A line-for-line Python port of the official FSRS-7 (open-spaced-repetition/fsrs-rs v7.0.0, BSD-3-Clause), via the
MIT-licensed Haskell transcription kutyel/haskell-fsrs `src/FSRS/Algorithm.hs`. tests/test_fsrs7.py checks it against
that library's golden vectors (generated from the reference) to 1e-11.

The card is two memory traces (slow S, fast S) and a difficulty D. Recall is a blend of two power curves. Time is in
fractional days, so answers on the same day count: every graded answer is one event (README section on reviews).

Pure Python on purpose: it runs inside every answer. The nightly tuner (fsrs7_tune.py) has a numpy batch version that
must agree with this one (tested).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime, timedelta

# Defaults: fsrs-rs FSRS-7 (34 weights). 0-3 initial S by grade, 4-6 difficulty, 7-14 slow trace, 15-22 fast trace,
# 23-30 forgetting curve, 31-33 curve modulation.
DEFAULT_WEIGHTS: tuple[float, ...] = (
    0.1104, 2.2395, 3.9221, 11.7841, 6.1686, 0.6457, 3.6807, 1.9795, 0.0, 1.3826, 0.7024, 0.5999, 0.8146, 0.6398,
    1.0, 1.3207, 0.6707, 3.8668, 0.4416, 0.0934, 1.8631, 0.6162, 1.0869, 0.1567, 0.0801, 0.2421, 0.9464, 0.1433,
    0.7145, 0.0, 0.5667, 0.3734, 0.5333, 0.3048,
)  # fmt: skip
N_WEIGHTS = 34
# Official per-weight bounds (the upstream optimiser's clipper) and ordering w0<=w1<=w2<=w3, w25<=w26.
BOUNDS: tuple[tuple[float, float], ...] = (
    (1e-4, 50.0), (1e-4, 100.0), (1e-4, 100.0), (1e-4, 100.0),
    (1.0, 10.0), (0.001, 4.0), (0.1, 4.0),
    (0.0, 4.0), (0.0, 1.2), (0.3, 3.0), (0.01, 1.5), (0.1, 1.0), (0.0, 3.5), (0.0, 1.0), (1.0, 7.0),
    (0.0, 4.0), (0.0, 2.0), (0.5, 6.0), (0.001, 1.5), (0.001, 1.0), (0.0, 5.0), (0.0, 1.0), (1.0, 7.0),
    (0.01, 0.25), (0.01, 0.95), (0.2, 0.85), (0.5, 0.99), (0.01, 1.0), (0.1, 1.0), (0.0, 0.9), (0.1, 1.1),
    (0.0, 1.0), (0.0, 0.6), (0.0, 0.6),
)  # fmt: skip
ORDER = ((0, 1), (1, 2), (2, 3), (25, 26))
S_MIN, S_MAX, D_MIN, D_MAX = 1e-4, 36500.0, 1.0, 10.0
R_FLOOR, FAST_RATIO = 1e-5, 0.8
MIN_INTERVAL_DAYS = 1.0  # reviews are scheduled on a later day; same-day answers still update the card
MAX_INTERVAL_DAYS = 36500.0
AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4


def check(weights: Sequence[float]) -> tuple[float, ...]:
    w = tuple(float(x) for x in weights)
    if len(w) != N_WEIGHTS:
        raise ValueError(f"FSRS-7 needs {N_WEIGHTS} weights, got {len(w)} (FSRS-6 weights are no longer accepted)")
    return w


def clip(weights: Sequence[float]) -> tuple[float, ...]:
    """The official clipper: each weight into its bounds, then the ordering restored by raising the larger index."""
    w = [min(max(x, lo), hi) for x, (lo, hi) in zip(check(weights), BOUNDS, strict=True)]
    for i, j in ORDER:
        w[j] = max(w[j], w[i])
    return tuple(w)


def _cs(s: float) -> float:
    return min(max(s, S_MIN), S_MAX)


def _cd(d: float) -> float:
    return min(max(d, D_MIN), D_MAX)


def _fast_curve(w, t: float, sf: float) -> float:
    sf = _cs(sf)
    dec = -min(max(w[23] * sf ** (w[33] - 0.3), 0.01), 0.95)
    rate = (math.exp(min(60.0, math.log(w[25]) / dec)) - 1) / sf
    return (1 + rate * max(t, 0.0)) ** dec


def recall_at(w, t: float, s: float, d: float, sf: float) -> float:
    """Probability of recall t days after the last event, for state (S, D, S_fast)."""
    t, s, d, sf = max(t, 0.0), _cs(s), _cd(d), _cs(sf)
    r1 = _fast_curve(w, t, sf)
    dec2 = -min(max(w[24], 0.01), 0.95)
    rate2 = (w[26] ** (1 / dec2) - 1) * math.exp((d - 5) * (w[32] - 0.3)) / s
    r2 = (1 + rate2 * t) ** dec2
    w1 = w[27] * sf ** (-w[29])
    w2 = w[28] * s ** w[30] * math.exp((d - 5) * (w[31] - 0.5))
    return ((w1 * r1 + w2 * r2) / (w1 + w2)) * (1 - 2 * R_FLOOR) + R_FLOOR


def _raw_d0(w, g: int) -> float:
    return w[4] - math.exp(w[5] * (g - 1)) + 1


def _after(w, base: int, s: float, d: float, r: float, g: int) -> float:
    fail = w[base + 3] * ((s + 1) ** w[base + 4] - 1) * math.exp((1 - r) * w[base + 5])
    post = min(s, fail)
    if g == AGAIN:
        return _cs(post)
    bonus = (w[base + 6] if g == HARD else 1.0) * (w[base + 7] if g == EASY else 1.0)
    inc = 1 + math.exp(w[base] - 1.5) * (11 - d) * s ** (-w[base + 1]) * (math.exp((1 - r) * w[base + 2]) - 1) * bonus
    return _cs(max(post, s * inc))


def start(w, g: int) -> tuple[float, float, float]:
    s0 = w[g - 1]
    return _cs(s0), _cd(_raw_d0(w, g)), _cs(FAST_RATIO * s0)


def step(w, state: tuple[float, float, float], t: float, g: int) -> tuple[float, tuple[float, float, float]]:
    """One graded answer t days after the previous one: (recall just before it, new state)."""
    s, d, sf = state
    t, d = max(t, 0.0), _cd(d)
    r = recall_at(w, t, s, d, sf)
    slow = _after(w, 7, _cs(s), d, r, g)
    fast = _after(w, 15, _cs(sf), d, _fast_curve(w, t, sf), g)
    if g == AGAIN:
        fast = min(fast, FAST_RATIO * slow)
    delta = -w[6] * (g - 3)
    if g == AGAIN:
        delta *= r + 0.1
    d_new = _cd(0.01 * _raw_d0(w, EASY) + 0.99 * (d + delta * (10 - d) / 9))
    return r, (_cs(slow), d_new, _cs(fast))


def replay(w, events: Sequence[tuple[float, int]]) -> tuple[float, float, float] | None:
    """State after [(days since the previous event, grade), ...]; the first event's gap is ignored."""
    if not events:
        return None
    state = start(w, events[0][1])
    for t, g in events[1:]:
        _, state = step(w, state, t, g)
    return state


def interval_days(w, state: tuple[float, float, float], retention: float) -> float:
    """Days until recall falls to `retention` (recall only falls with time, so bisection on log t is exact)."""
    s, d, sf = state
    lo, hi = math.log(1 / 86400), math.log(MAX_INTERVAL_DAYS)
    if recall_at(w, math.exp(hi), s, d, sf) >= retention:
        return MAX_INTERVAL_DAYS
    if recall_at(w, math.exp(lo), s, d, sf) <= retention:
        return math.exp(lo)
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if recall_at(w, math.exp(mid), s, d, sf) > retention:
            lo = mid
        else:
            hi = mid
    return math.exp(0.5 * (lo + hi))


class Fsrs7:
    """FSRS-7 over a card history [(datetime, grade), ...] in time order."""

    def __init__(self, weights: Sequence[float] = DEFAULT_WEIGHTS, retention: float = 0.90):
        self.w = clip(weights)
        self.retention = retention

    @staticmethod
    def events(history: Sequence[tuple[datetime, int]]) -> list[tuple[float, int]]:
        out, prev = [], None
        for at, g in history:
            out.append((0.0 if prev is None else max(0.0, (at - prev).total_seconds() / 86400), int(g)))
            prev = at
        return out

    def state(self, history):
        return replay(self.w, self.events(history))

    def predictions(self, history) -> list[float]:
        """Recall predicted just before each answer after the first."""
        ev = self.events(history)
        if not ev:
            return []
        out, st = [], start(self.w, ev[0][1])
        for t, g in ev[1:]:
            r, st = step(self.w, st, t, g)
            out.append(r)
        return out

    def recall(self, history, now: datetime) -> float | None:
        st = self.state(history)
        if st is None:
            return None
        return recall_at(self.w, (now - history[-1][0]).total_seconds() / 86400, *st)

    def due(self, history) -> datetime | None:
        st = self.state(history)
        if st is None:
            return None
        days = max(MIN_INTERVAL_DAYS, interval_days(self.w, st, self.retention))
        return history[-1][0] + timedelta(days=days)
