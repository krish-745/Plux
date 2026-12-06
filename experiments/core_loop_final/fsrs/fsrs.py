"""FSRS-6 as a Scheduler, plus the offline fit that tunes it on pooled answers (steps 2 and 3 of the pipeline).

Formulas follow open-spaced-repetition/py-fsrs fsrs/scheduler.py (MIT licence), written out here so the engine has no
dependency and runs deterministically. `weights` is the 21-number FSRS-6 array. Live weights are a frozen config file
(`engine/data/fsrs_params.json`): they change only when `fit_pooled` has produced a new file and `adopt_if_better` has
said yes on held-out answers, never at runtime. Without a file the stock defaults apply.

Events: the first assessed answer starts the card; later answers on the same calendar day as the previous event are
skipped (FSRS-6's same-day rule is not modelled); every later answer is one review event with its grade.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from pathlib import Path

from experiments.core_loop_final.fsrs.review import LADDER, Review

DEFAULT_WEIGHTS = (0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835,
                   0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542)
PARAMS_PATH = Path(__file__).parent / "data" / "fsrs_params.json"
GUESS, SLIP = 0.25, 0.05  # a 4-option item: a failed recall can still be a lucky guess, a known one a slip


def p_correct(recall: float) -> float:
    return GUESS + (1 - GUESS - SLIP) * recall


def load_weights(path: Path = PARAMS_PATH) -> tuple[float, ...]:
    if path.exists():
        w = json.loads(path.read_text())["weights"]
        if len(w) != 21:
            raise ValueError(f"{path}: expected 21 FSRS-6 weights, got {len(w)}")
        return tuple(w)
    return DEFAULT_WEIGHTS


class FsrsScheduler:
    """`scale` stretches or shrinks stability for one student (personal.py); `topic_mult` does the same for one card."""

    name = "fsrs"

    def __init__(self, weights: Sequence[float] | None = None, retention: float = 0.9, scale: float = 1.0,
                 topic_mult: float = 1.0):
        self.w = tuple(weights) if weights is not None else load_weights()
        self.retention, self.scale, self.topic_mult = retention, scale, topic_mult
        self.decay = -self.w[20]
        self.factor = 0.9 ** (1 / self.decay) - 1

    # -- state machine over a history -------------------------------------------------------------------------
    def _d0(self, g: int) -> float:
        return min(10.0, max(1.0, self.w[4] - math.exp(self.w[5] * (g - 1)) + 1))

    def _recall(self, t: float, s: float) -> float:
        return (1 + self.factor * max(t, 0.0) / (s * self.scale * self.topic_mult)) ** self.decay

    def replay(self, history: Sequence[Review], predict: bool = False):
        """Walk the history. Returns (stability, difficulty, last_at, predictions); predictions is a list of
        (review, predicted recall just before that answer) when `predict` is set."""
        w, preds = self.w, []
        if not history:
            return None
        g0 = history[0].grade
        s, d, last = max(0.01, w[g0 - 1]), self._d0(g0), history[0].at
        for r in history[1:]:
            if r.at.date() == last.date():
                continue
            t = (r.at - last).total_seconds() / 86400
            rec = self._recall(t, s)
            if predict:
                preds.append((r, rec))
            g = r.grade
            if g >= 2:
                hard = w[15] if g == 2 else 1.0
                easy = w[16] if g == 4 else 1.0
                s = s * (1 + math.exp(w[8]) * (11 - d) * s ** (-w[9]) * (math.exp((1 - rec) * w[10]) - 1) * hard * easy)
            else:
                lapse = w[11] * d ** (-w[12]) * ((s + 1) ** w[13] - 1) * math.exp((1 - rec) * w[14])
                s = min(lapse, s / math.exp(w[17] * w[18]))
            d = d + (-w[6] * (g - 3)) * (10 - d) / 9
            d = min(10.0, max(1.0, w[7] * self._d0(4) + (1 - w[7]) * d))
            s, last = max(0.01, s), r.at
        return s, d, last, preds

    # -- Scheduler ------------------------------------------------------------------------------------------
    def due(self, history: Sequence[Review]) -> datetime | None:
        st = self.replay(history)
        if st is None:
            return None
        s, _, last, _ = st
        days = self.scale * self.topic_mult * s / self.factor * (self.retention ** (1 / self.decay) - 1)
        return last + timedelta(days=max(1, round(days)))

    def level(self, history: Sequence[Review], now: datetime) -> float | None:
        st = self.replay(history)
        if st is None:
            return None
        s, _, last, _ = st
        return self._recall((now - last).total_seconds() / 86400, s)


# ------------------------------------------------------------------------------------------------ offline fit

FIT_IDX = (0, 1, 2, 3, 8, 9, 10, 11, 20)  # initial stabilities, growth, spacing, lapse, decay: the rest stay at default
BOUNDS = {20: (0.1, 0.8)}  # decay; the others stay within 0.25x to 4x of their default


def _bound(i: int, v: float) -> float:
    lo, hi = BOUNDS.get(i, (DEFAULT_WEIGHTS[i] * 0.25, DEFAULT_WEIGHTS[i] * 4))
    return min(max(v, lo), hi)


def log_loss(histories: Sequence[Sequence[Review]], make: Callable, half_life_days: float | None = None,
             since: datetime | None = None) -> float:
    """Mean (recency-weighted) log loss of a scheduler's predicted recall against what students answered. With
    `since`, only answers on or after that moment are scored (the earlier ones still build the state)."""
    newest = max((h[-1].at for h in histories if h), default=None)
    tot = wt = 0.0
    for h in histories:
        if len(h) < 2:
            continue
        for r, rec in make().replay(h, predict=True)[3]:
            if since is not None and r.at < since:
                continue
            p = min(max(p_correct(rec), 1e-4), 1 - 1e-4)
            age = (newest - r.at).total_seconds() / 86400
            weight = 1.0 if half_life_days is None else 0.5 ** (age / half_life_days)
            tot += weight * -math.log(p if r.passed else 1 - p)
            wt += weight
    return tot / wt if wt else float("inf")


def ladder_log_loss(histories: Sequence[Sequence[Review]]) -> float:
    """The same score for the ladder's bucket level, so a fitted model has something fair to beat."""
    tot = n = 0.0
    for h in histories:
        for i in range(1, len(h)):
            if h[i].at.date() == h[i - 1].at.date():
                continue
            p = min(max(p_correct(LADDER.level(h[:i], h[i].at)), 1e-4), 1 - 1e-4)
            tot += -math.log(p if h[i].passed else 1 - p)
            n += 1
    return tot / n if n else float("inf")


def fit_pooled(histories: Sequence[Sequence[Review]], base: Sequence[float] = DEFAULT_WEIGHTS,
               half_life_days: float | None = None, prior_sd: float = 0.7, sweeps: int = 3) -> dict:
    """Coordinate descent on FIT_IDX over answers pooled from many students. A Gaussian prior on each log weight
    (sd `prior_sd`, counted in total nats so more answers loosen it) keeps a few answers from throwing a weight to its
    bound. Returns weights and which ones hit a bound."""
    w = list(base)
    n_answers = sum(len(h) - 1 for h in histories if len(h) > 1) or 1

    def obj(ws):
        reg = sum(math.log(ws[i] / base[i]) ** 2 for i in FIT_IDX) / (2 * prior_sd ** 2 * n_answers)
        return log_loss(histories, lambda: FsrsScheduler(ws), half_life_days) + reg

    best = obj(w)
    for step in (0.5, 0.25, 0.1)[:sweeps]:
        for _ in range(30):  # keep stepping at this size until no weight improves
            improved = False
            for i in FIT_IDX:
                for f in (1 + step, 1 / (1 + step)):
                    cand = list(w)
                    cand[i] = _bound(i, w[i] * f)
                    if cand[i] != w[i] and (o := obj(cand)) < best - 1e-9:
                        w, best, improved = cand, o, True
            if not improved:
                break
    lo_hi = {i: BOUNDS.get(i, (base[i] * 0.25, base[i] * 4)) for i in FIT_IDX}
    edge = [i for i in FIT_IDX if abs(w[i] - lo_hi[i][0]) < 1e-9 or abs(w[i] - lo_hi[i][1]) < 1e-9]
    return {"weights": tuple(w), "objective": best, "edge": edge}


def adopt_if_better(fitted: Sequence[float], held_out: Sequence[Sequence[Review]],
                    base: Sequence[float] = DEFAULT_WEIGHTS, margin: float = 0.002) -> dict:
    """The guard. The fitted weights go live only if, on answers never used to fit, they beat both the base weights and
    the ladder's own bucket level by `margin` nats."""
    f = log_loss(held_out, lambda: FsrsScheduler(fitted))
    b = log_loss(held_out, lambda: FsrsScheduler(base))
    lad = ladder_log_loss(held_out)
    return {"adopt": f < b - margin and f < lad - margin, "fitted": f, "base": b, "ladder": lad}


def save_weights(weights: Sequence[float], meta: dict, path: Path = PARAMS_PATH) -> None:
    path.write_text(json.dumps({"weights": list(weights), **meta}, indent=1, sort_keys=True) + "\n")
