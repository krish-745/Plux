"""B1PL mastery: a Bayesian 1PL posterior over the learner's ability on one skill, on the question picker's IRT scale.

Two levels:
- Proven: P(the learner answers a typical question of the skill right with chance >= target) >= tau, then the
  core loop's gate (2 clean answers on 2 families) and a fresh unaided confirm question.
- Advanced proven (once proven): the same posterior judged at the skill's hard band (top third of item b) >= tau_adv,
  plus 2 different hard questions right unaided, plus 1 of them answered in a timed, mock or mixed set.

Every answer is graded credit y in [0, 1] with weight w (credit()):
- hints: 0.7 per hint, worked steps count twice;
- retries: 0.5 per extra attempt for MCQ and short answers, 0.85 for code and long answers;
- solution shown: y = 0, half weight;
- resources: 0.8 when a lesson or worked example on the skill was opened since the previous answer (reviewing the
  solution of an answered question is not a resource);
- answer changed before submitting: 0.85;
- time (not for long answers, only when the item has an expected time): slow (> 2x) 0.85; a rapid MCQ right
  (< 0.2x) counts half;
- repeated question: half weight; a second miss in a row: 1.25x weight;
- forgetting: the posterior relaxes to the prior with a 30-day half-life.

Vendored from experiments/kt_real_data/bayes1pl.py (numpy replaced by math, same formulas). Evidence:
experiments/mastery_bench/results/SUMMARY.md (DBE-KT22, KDD Cup 2010, CodeBench, EdNet).
"""

from __future__ import annotations

import math
from datetime import datetime

from .mastery import Signal

ENGINE = "b1pl"

B1PL_PARAMS: dict = {
    "grid_lo": -5.0, "grid_hi": 6.0, "grid_n": 221, "prior_mu": 0.0, "prior_sd": 1.5,
    "target": 0.70, "tau": 0.80, "tau_adv": 0.90,
    "hint_factor": 0.7, "retry_factor": 0.5, "retry_factor_long": 0.85,
    "w_reveal": 0.5, "resource_factor": 0.8, "change_factor": 0.85,
    "slow_ratio": 2.0, "t_slow": 0.85, "rapid_ratio": 0.2, "w_rapid": 0.5,
    "w_repeat": 0.5, "m_rep": 1.25, "half_life_days": 30.0,
    "hard_passes": 2, "timed_passes": 1,
}


def _sig(x: float) -> float:
    x = max(-35.0, min(35.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def credit(s: Signal, first_exposure: bool, miss_streak: int, p: dict) -> tuple[float, float]:
    """(graded credit y, evidence weight w) for one answer."""
    if s.revealed:
        return 0.0, p["w_reveal"]
    w = 1.0
    if not (s.final_correct if s.final_correct is not None else s.first_correct):
        y = 0.0
    else:
        y = 1.0
        steps = sum(1 for k in s.hint_kinds if k == "step")
        if s.hints_before_first:
            y *= p["hint_factor"] ** (s.hints_before_first + steps)
        if not s.first_correct or s.attempts > 1:
            f = p["retry_factor_long"] if s.long_answer else p["retry_factor"]
            y *= f ** max(1, s.attempts - 1)
        if s.resources_before:
            y *= p["resource_factor"]
        if s.answer_changed:
            y *= p["change_factor"]
        if not s.long_answer and s.active_ms and s.expected_ms:
            r = s.active_ms / s.expected_ms
            if r > p["slow_ratio"]:
                y *= p["t_slow"]
            elif y == 1.0 and s.n_options and r < p["rapid_ratio"]:
                w *= p["w_rapid"]
    if not first_exposure:
        w *= p["w_repeat"]
    if not s.first_correct and miss_streak + 1 >= 2:
        w *= p["m_rep"]
    return y, w


def unaided_right(s: Signal) -> bool:
    return (s.first_correct is True and s.attempts <= 1 and s.hints_before_first == 0 and not s.revealed
            and not s.resources_before and s.first_exposure)


class B1PLMastery:
    """Mastery for one (learner, skill). Same interface as mastery.MasteryScore, plus the Advanced level."""

    engine = ENGINE

    def __init__(self, params: dict | None = None):
        self.p = {**B1PL_PARAMS, **(params or {})}
        p = self.p
        n = int(p["grid_n"])
        step = (p["grid_hi"] - p["grid_lo"]) / (n - 1)
        self.grid = [p["grid_lo"] + i * step for i in range(n)]
        lp = [-0.5 * ((t - p["prior_mu"]) / p["prior_sd"]) ** 2 for t in self.grid]
        top = max(lp)
        prior = [math.exp(v - top) for v in lp]
        z = sum(prior)
        self.prior = [v / z for v in prior]
        self._fresh()

    def _fresh(self) -> None:
        self.post = list(self.prior)
        self.last_at: datetime | None = None
        self.seen: set[str] = set()
        self.miss_streak = 0
        self.clean = 0
        self.families: set[str] = set()
        self.b_ref = 0.0
        self.b_hard: float | None = None
        self.hard_items: set[str] = set()
        self.timed_hard: set[str] = set()
        self.advanced_at: str | None = None

    # ---------------------------------------------------------------- evidence
    def update(self, s: Signal) -> None:
        p = self.p
        if s.b_ref is not None:
            self.b_ref = s.b_ref
        if s.b_hard is not None:
            self.b_hard = s.b_hard
        if self.last_at is not None:
            days = max(0.0, (s.at - self.last_at).total_seconds() / 86400)
            f = 0.5 ** (days / p["half_life_days"])
            if f < 1.0:
                self.post = [f * a + (1 - f) * b for a, b in zip(self.post, self.prior, strict=True)]
        self.last_at = s.at
        answered = s.first_correct is not None or s.revealed
        if answered:
            y, w = credit(s, s.item_id not in self.seen, self.miss_streak, p)
            b = s.b if s.b is not None else 0.0
            c = s.c or 0.0
            logs = []
            for t, q in zip(self.grid, self.post, strict=True):
                pr = min(1 - 1e-12, max(1e-12, c + (1 - c) * _sig(t - b)))
                logs.append(math.log(max(q, 1e-300)) + w * (y * math.log(pr) + (1 - y) * math.log1p(-pr)))
            top = max(logs)
            post = [math.exp(v - top) for v in logs]
            z = sum(post)
            self.post = [v / z for v in post]
            self.miss_streak = self.miss_streak + 1 if not s.first_correct else 0
        self.seen.add(s.item_id)
        if s.kind == "practice" and unaided_right(s):
            self.clean += 1
            self.families.add(s.family)
        if unaided_right(s) and self.b_hard is not None and s.b is not None and s.b >= self.b_hard:
            self.hard_items.add(s.item_id)
            if s.timed:
                self.timed_hard.add(s.item_id)

    # ---------------------------------------------------------------- levels
    def p_mastered(self, b: float | None = None) -> float:
        t = self.p["target"]
        cut = (self.b_ref if b is None else b) + math.log(t / (1 - t))
        return float(sum(q for g, q in zip(self.grid, self.post, strict=True) if g >= cut))

    def score(self) -> float:
        return self.p_mastered()

    def ready(self) -> bool:
        return self.p_mastered() >= self.p["tau"]

    def wants_confirm(self) -> bool:
        return self.ready() and self.clean >= 2 and len(self.families) >= 2

    def on_confirm(self, s: Signal) -> bool:
        """True = certify (Proven): the gate held before this answer and the confirm is right and unaided."""
        gate = self.wants_confirm()
        self.update(s)
        return gate and unaided_right(s)

    def advanced_score(self) -> float | None:
        return self.p_mastered(self.b_hard) if self.b_hard is not None else None

    def advanced_ready(self) -> bool:
        """Advanced proven (asked once proven): confident at the hard band, 2 hard unaided rights, 1 of them timed."""
        if self.b_hard is None:
            return False
        tau = max(self.p["tau"], self.p["tau_adv"])
        return (self.p_mastered(self.b_hard) >= tau and len(self.hard_items) >= self.p["hard_passes"]
                and len(self.timed_hard) >= self.p["timed_passes"])

    def mark_advanced(self, at: datetime) -> None:
        self.advanced_at = self.advanced_at or at.isoformat()

    def reset(self) -> None:
        """A proven skill lapsed: start again from the prior (both levels are lost)."""
        self._fresh()

    # ---------------------------------------------------------------- persistence
    def to_dict(self) -> dict:
        return {
            "engine": ENGINE, "params": {**self.p, "bar": self.p["tau"]},
            "post": [round(q, 12) for q in self.post],
            "last_at": self.last_at.isoformat() if self.last_at else None,
            "seen": sorted(self.seen), "miss_streak": self.miss_streak, "clean": self.clean,
            "families": sorted(self.families), "b_ref": self.b_ref, "b_hard": self.b_hard,
            "hard_items": sorted(self.hard_items), "timed_hard": sorted(self.timed_hard),
            "advanced_at": self.advanced_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> B1PLMastery:
        params = {k: v for k, v in d["params"].items() if k != "bar"}
        m = cls(params)
        post = [float(x) for x in d["post"]]
        z = sum(post)
        m.post = [x / z for x in post] if len(post) == len(m.grid) and z > 0 else list(m.prior)
        m.last_at = datetime.fromisoformat(d["last_at"]) if d.get("last_at") else None
        m.seen = set(d.get("seen", ()))
        m.miss_streak = int(d.get("miss_streak", 0))
        m.clean = int(d.get("clean", 0))
        m.families = set(d.get("families", ()))
        m.b_ref = float(d.get("b_ref", 0.0))
        m.b_hard = d.get("b_hard")
        m.hard_items = set(d.get("hard_items", ()))
        m.timed_hard = set(d.get("timed_hard", ()))
        m.advanced_at = d.get("advanced_at")
        return m
