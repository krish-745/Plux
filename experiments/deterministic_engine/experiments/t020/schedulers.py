"""A2 review schedulers. Interface: start(day) after the card is Proven; next_day() -> float; record(day, passed)."""
from __future__ import annotations

import math

# FSRS-6 default weights and formulas, from open-spaced-repetition/py-fsrs fsrs/scheduler.py (MIT licence),
# fetched 2026-11-14. Implemented here from those formulas; no dependency added.
FSRS6_W = [0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835, 0.0614,
           0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542]


class Fixed:
    """A2-a. 1, 3, 7, 14, 30, 60, 120 days; a failed review restarts the ladder."""
    name, complexity = "fixed", 1
    LADDER = [1, 3, 7, 14, 30, 60, 120]

    def start(self, day):
        self.k, self.last = 0, day

    def next_day(self):
        return self.last + self.LADDER[min(self.k, len(self.LADDER) - 1)]

    def record(self, day, passed):
        self.k = self.k + 1 if passed else 0
        self.last = day


class SM2:
    """A2-b. SuperMemo-2 (Anki's old default). A pass is quality 4, a fail quality 1."""
    name, complexity = "sm2", 2

    def start(self, day):
        self.ef, self.n, self.i, self.last = 2.5, 1, 1.0, day

    def next_day(self):
        return self.last + self.i

    def record(self, day, passed):
        q = 4 if passed else 1
        if passed:
            self.n += 1
            self.i = 1.0 if self.n == 1 else 6.0 if self.n == 2 else round(self.i * self.ef)
        else:
            self.n, self.i = 0, 1.0
        self.ef = max(1.3, self.ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))
        self.last = day


class FSRS:
    """A2-c. FSRS-6 with default weights, desired retention 0.9. A pass is Good (3), a fail Again (1)."""
    name, complexity = "fsrs", 3

    def __init__(self, retention=0.9, w=FSRS6_W):
        self.w, self.r = w, retention
        self.decay = -w[20]
        self.factor = 0.9 ** (1 / self.decay) - 1

    def _d0(self, g):
        return min(10.0, max(1.0, self.w[4] - math.exp(self.w[5] * (g - 1)) + 1))

    def start(self, day):
        self.s, self.d, self.last = self.w[2], self._d0(3), day  # Proven counts as a first Good

    def _R(self, t):
        return (1 + self.factor * t / self.s) ** self.decay

    def next_day(self):
        i = self.s / self.factor * (self.r ** (1 / self.decay) - 1)
        return self.last + max(1, round(i))

    def record(self, day, passed):
        w, g = self.w, 3 if passed else 1
        R = self._R(day - self.last)
        if passed:
            s = self.s * (1 + math.exp(w[8]) * (11 - self.d) * self.s ** (-w[9]) * (math.exp((1 - R) * w[10]) - 1))
        else:
            long = w[11] * self.d ** (-w[12]) * ((self.s + 1) ** w[13] - 1) * math.exp((1 - R) * w[14])
            s = min(long, self.s / math.exp(w[17] * w[18]))
        dd = -w[6] * (g - 3)
        d = self.d + dd * (10 - self.d) / 9
        d = w[7] * self._d0(4) + (1 - w[7]) * d
        self.s, self.d, self.last = max(0.01, s), min(10.0, max(1.0, d)), day


class HLR:
    """A2-d. Half-life regression (Settles & Meeder 2016): h = 2^(theta . x), x = (1, sqrt(1+right), sqrt(1+wrong));
    review when predicted recall falls to 0.9. theta is fitted on a held-out seed (a2_review.fit_hlr)."""
    name, complexity = "hlr", 3
    theta = (2.0, 0.5, -0.5)

    def start(self, day):
        self.right, self.wrong, self.last = 1, 0, day

    def half_life(self):
        t0, t1, t2 = self.theta
        return 2 ** (t0 + t1 * math.sqrt(1 + self.right) + t2 * math.sqrt(1 + self.wrong))

    def next_day(self):
        return self.last + max(1, round(-self.half_life() * math.log2(0.9)))

    def record(self, day, passed):
        self.right += passed
        self.wrong += not passed
        self.last = day


A2_ARMS = {"fixed": Fixed, "sm2": SM2, "fsrs": FSRS, "hlr": HLR}
