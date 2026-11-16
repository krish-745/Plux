"""Ground-truth memory and the revision schedulers under test (stand-alone: pure Python, no app code, no network).

A simulated card has a hidden stability S (days for recall to fall from 100% to 90%). Recall after t days is
exp-shaped or power-law, and a review grows S more when it comes later ("spacing") or not ("flat"). The four
shapes are the same four T020 A2 used. A student's answer is a 4-option item: guess 0.25, slip 0.05.
The schedulers only ever see (day, passed); they never see S.
"""
from __future__ import annotations

import math
import random

from experiments.t020.schedulers import FSRS, SM2, Fixed  # read-only reuse of the T020 A2 arms

GUESS, SLIP = 0.25, 0.05
D_PL = 0.5
F_PL = 0.9 ** (-1 / D_PL) - 1  # so R(S) = 0.9
GAIN, B_SPACE = 8.0, 2.0
SHAPES = {"exp_flat": ("exp", False), "power_flat": ("power", False),
          "exp_spacing": ("exp", True), "power_spacing": ("power", True)}
S0_DAYS = 2.3  # FSRS-6 default initial stability for a first Good


def r_true(kind, t, s):
    t = max(t, 0.0)
    return 0.9 ** (t / s) if kind == "exp" else (1 + F_PL * t / s) ** -D_PL


def p_correct(r):
    return GUESS + (1 - GUESS - SLIP) * r


def grow(s, r, passed, spacing):
    """Hidden stability after one review answered `passed` when true recall was r."""
    if not passed:
        return max(0.5, s * 0.3)
    r_eff = r if spacing else 0.9  # flat: a late review is worth no more than an on-time one
    return s * (1 + GAIN * (math.exp(B_SPACE * (1 - r_eff)) - 1) * s ** -0.2)


def pl(t, s):
    """The 'bucket level' a scheduler can show: power-law recall for an estimated stability s."""
    return (1 + F_PL * max(t, 0.0) / max(s, 1e-6)) ** -D_PL


# ------------------------------------------------------------------ schedulers (start / next_day / record / predict)

class Ladder(Fixed):
    """The shipped ladder (engine/review.py). Its bucket level takes the current rung interval as stability."""
    name = "ladder"

    def predict(self, day):
        return pl(day - self.last, self.LADDER[min(self.k, len(self.LADDER) - 1)])


class SM2P(SM2):
    name = "sm2"

    def predict(self, day):
        return pl(day - self.last, self.i)


class FSRSK(FSRS):
    """FSRS-6 with default weights, plus one fitted scale k on stability (k=1 is the stock default)."""
    name = "fsrs"

    def __init__(self, retention=0.9, k=1.0, g=1.0):
        super().__init__(retention)
        self.k, self.g = k, g  # k scales stability; g scales how much a pass grows it (g=1 is stock)

    def record(self, day, passed):
        old = self.s
        super().record(day, passed)
        if passed and self.g != 1.0:
            self.s = max(0.01, old + self.g * (self.s - old))

    def _R(self, t):
        return (1 + self.factor * max(t, 0.0) / (self.s * self.k)) ** self.decay

    def next_day(self):
        i = self.k * self.s / self.factor * (self.r ** (1 / self.decay) - 1)
        return self.last + max(1, round(i))

    def predict(self, day):
        return self._R(day - self.last)


# ------------------------------------------------------------------ fitting k (the "tuner")

K_GRID = [0.25 * 1.2 ** i for i in range(16)]  # 0.25 .. ~4


def row_loss(pred_r, passed):
    p = min(max(p_correct(pred_r), 1e-4), 1 - 1e-4)
    return -math.log(p if passed else 1 - p)


def replay_loss(histories, make):
    """Mean log loss of a model on (start_day, [(day, passed)...]) histories, predicting before each answer."""
    tot, n = 0.0, 0
    for start, rows in histories:
        m = make()
        m.start(start)
        for d, ok in rows:
            tot += row_loss(m.predict(d), ok)
            n += 1
            m.record(d, ok)
    return tot / n if n else float("inf")


G_GRID = [0.4, 0.7, 1.0, 1.5]


def fit_k(histories):
    return min(K_GRID, key=lambda k: replay_loss(histories, lambda: FSRSK(k=k)))


def fit_kg(histories):
    """Two-number fit: stability scale and growth multiplier. Returns (k, g)."""
    return min(((k, g) for k in K_GRID for g in G_GRID), key=lambda kg: replay_loss(histories, lambda: FSRSK(k=kg[0], g=kg[1])))


def on_edge(k, g=1.0):
    return k in (K_GRID[0], K_GRID[-1]) or g in (G_GRID[0], G_GRID[-1])


class Tuner:
    """Pooled, batch tuner for the hybrid. Refits every `every` days once `min_reviews` real answers exist.
    With `guard`, the fitted scale goes live only if it beats the ladder's own bucket level on held-out cards."""

    def __init__(self, min_reviews, guard=True, every=7, two=False):
        self.min_reviews, self.guard, self.every, self.two = min_reviews, guard, every, two
        self.k, self.g, self.version, self.last_fit, self.fits, self.edge_fits = None, 1.0, 0, 0, 0, 0

    def maybe_refit(self, day, histories):
        if day - self.last_fit < self.every:
            return
        self.last_fit = day
        if sum(len(r) for _, r in histories) < self.min_reviews:
            return
        train, test = histories[0::2], histories[1::2]
        k, g = fit_kg(train) if self.two else (fit_k(train), 1.0)
        self.fits += 1
        self.edge_fits += on_edge(k, g)
        if self.guard and replay_loss(test, lambda: FSRSK(k=k, g=g)) >= replay_loss(test, Ladder) - 0.002:
            k = None
        if (k, g if k else 1.0) != (self.k, self.g):
            self.k, self.g, self.version = k, (g if k else 1.0), self.version + 1


class Hybrid:
    """Ladder until the tuner has enough real answers and proves itself; then fitted FSRS, rebuilt from the card's history."""
    name = "hybrid"

    def __init__(self, tuner):
        self.tuner, self.lad, self.hist, self.fs, self.ver = tuner, Ladder(), [], None, -1

    def start(self, day):
        self.start_day = day
        self.lad.start(day)

    def _sync(self):
        if self.ver == self.tuner.version:
            return
        self.ver = self.tuner.version
        if self.tuner.k is None:
            self.fs = None
            return
        self.fs = FSRSK(k=self.tuner.k, g=self.tuner.g)
        self.fs.start(self.start_day)
        for d, ok in self.hist:
            self.fs.record(d, ok)

    def _cur(self):
        self._sync()
        return self.fs or self.lad

    def next_day(self):
        return self._cur().next_day()

    def predict(self, day):
        return self._cur().predict(day)

    def record(self, day, passed):
        self.hist.append((day, passed))
        self.lad.record(day, passed)
        if self.fs:
            self.fs.record(day, passed)


# ------------------------------------------------------------------ cohort simulator

def make_cards(n_students, n_topics, speed, rng):
    cards = []
    for _ in range(n_students):
        stu = math.exp(rng.gauss(0, 0.4))
        for _ in range(n_topics):
            cards.append(S0_DAYS * speed * stu * math.exp(rng.gauss(0, 0.3)))
    return cards


def run_cohort(make_sched, shape, speed, seed, days=120, n_students=20, n_topics=8, tuner=None):
    """Every card starts just proven on day 0. Reviews fire on the scheduler's due date; the answer is noisy and
    the hidden stability grows or collapses. Returns load and retention against the hidden truth, plus the logs."""
    kind, spacing = SHAPES[shape]
    rng = random.Random(seed * 7919 + sum(map(ord, shape)))  # same students for every arm
    S = make_cards(n_students, n_topics, speed, rng)
    last = [0.0] * len(S)
    sch = [make_sched() for _ in S]
    for s in sch:
        s.start(0.0)
    nxt = [s.next_day() for s in sch]
    hist = [(0.0, []) for _ in S]
    reviews = kept85 = kept70 = 0
    rsum = se = 0.0
    for d in range(1, days + 1):
        for i, s in enumerate(sch):
            if d >= nxt[i]:
                r = r_true(kind, d - last[i], S[i])
                ok = rng.random() < p_correct(r)
                S[i] = grow(S[i], r, ok, spacing)
                last[i] = float(d)
                s.record(float(d), ok)
                hist[i][1].append((float(d), ok))
                nxt[i] = s.next_day()
                reviews += 1
            r = r_true(kind, d - last[i], S[i])
            rsum += r
            kept85 += r >= 0.85
            kept70 += r >= 0.70
            se += (s.predict(float(d)) - r) ** 2  # the bucket level we would show vs the hidden truth
        if tuner:
            tuner.maybe_refit(d, hist)
    n = len(S) * days
    return {"reviews_per_card": reviews / len(S), "retained": kept85 / n, "retained70": kept70 / n, "mean_r": rsum / n,
            "bucket_rmse": (se / n) ** 0.5, "histories": hist, "k": getattr(tuner, "k", None),
            "fits": getattr(tuner, "fits", 0), "edge_fits": getattr(tuner, "edge_fits", 0)}
