"""Seeded 70-day economy simulation (ECO-14). No model, no network.

Modelling assumptions (also printed in the receipt):
 A1 Every day draws from random.Random(f"{seed}:{day}:{kind}"), so a lapsed student and its stayed twin draw
    identical items on the days both are active.
 A2 p per item ~ Normal(0.6, 0.15) clamped to 0.2-0.95. Item weight: core 60%, support 30%, stretch 10%.
 A3 Strength: strong 75%, medium 25% (a hint). Nothing is shown the answer.
 A4 Each new check has a 10% chance of a level up (cycling 25, 60, 120) and every 60th check passes a milestone (200).
 A5 A day with reviews and a finished deck earns the 10-point deck reward. Reviews pay 5 x weight, weights as A2.
 A6 The day's time budget covers steady, light and irregular sessions fully; only the crammer passes the stop line,
    with half of the checks (floor) past it (ECO-10).
 A7 Day 1 starts a week. Steady: days 1-5 of each 7. Light: days 2 and 5. Crammer: day 6, 15 checks, no reviews.
    Irregular: each day active with probability 0.4, 1-4 checks, 1-3 reviews.
    Lapsed: steady, no activity on days 29-42, steady again from day 43. Stayed: the same steady student without the gap.
 A9 Momentum counts proof-days in days d-6..d, today included. A proof-day is any day with at least one pass.
 A10 A gap in CMB-01 is the difference in day numbers between consecutive proof-days.
 A11 Wallet: a light student buys a bronze pack as soon as they can afford one, at most one per week (ECO-02).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from evals.economy.config import DEFAULT
from evals.economy.points import ComebackRule, PrdReference

DAYS = 70
GAP_START, GAP_END = 29, 42


@dataclass(frozen=True)
class AssumptionInputs:
    hint_share: float = 0.25
    level_up_chance: float = 0.10
    p_mean: float = 0.60


DEFAULT_INPUTS = AssumptionInputs()

ASSUMPTIONS = [
    "A1 per-day RNG seeded from seed+day+kind; lapsed and stayed twins draw identical items on shared days",
    "A2 p ~ Normal(0.6,0.15) clamped 0.2-0.95; weight core 60%, support 30%, stretch 10%",
    "A3 strength strong 75%, medium 25% (hint); no answer-shown passes",
    "A4 10% level-up chance per new check (cycling 25,60,120); milestone every 60th check",
    "A5 deck-finished 10 on any day with reviews; reviews pay 5 x weight",
    "A6 only the crammer goes past the stop line: floor(half) of the 15 checks",
    "A7 steady days 1-5 of each 7 (3 checks+3 reviews); light days 2 and 5 (1+2); crammer day 6 (15 checks, no reviews); "
    "irregular p(active)=0.4 (1-4 checks, 1-3 reviews); lapsed gap on days 29-42",
    "A9 momentum counts proof-days in days d-6..d, today included",
    "A10 CMB-01 gap = difference in day numbers between consecutive proof-days",
    "A11 light student buys a 150 bronze pack when affordable, at most one per week",
]


def _wt(r: random.Random) -> str:
    x = r.random()
    return "core" if x < 0.6 else "support" if x < 0.9 else "stretch"


def _plan(kind: str, day: int, r: random.Random) -> tuple:
    """(new checks, reviews, checks past the stop line) for this student kind on this day."""
    dow = (day - 1) % 7 + 1
    if kind in ("steady", "stayed", "lapsed"):
        if kind == "lapsed" and GAP_START <= day <= GAP_END:
            return 0, 0, 0
        return (3, 3, 0) if dow <= 5 else (0, 0, 0)
    if kind == "light":
        return (1, 2, 0) if dow in (2, 5) else (0, 0, 0)
    if kind == "crammer":
        return (15, 0, 7) if dow == 6 else (0, 0, 0)
    if kind == "irregular":
        if r.random() < 0.4:
            return r.randint(1, 4), r.randint(1, 3), 0
        return 0, 0, 0
    raise ValueError(kind)


@dataclass(frozen=True)
class PassDraw:
    weight: str
    probability: float
    strength: str
    past_stop: bool
    level_up: bool


def activity(kind: str, seed: int, day: int, inputs: AssumptionInputs) -> tuple[list[PassDraw], list[str]]:
    """Draw the same synthetic checks and reviews for either rewards implementation."""
    r = random.Random(f"{seed}:{day}:{'stayed' if kind in ('stayed', 'lapsed') else kind}")
    n_checks, n_reviews, n_past = _plan(kind, day, r)
    checks = []
    for i in range(n_checks):
        p = min(0.95, max(0.2, r.gauss(inputs.p_mean, 0.15)))
        strength = "strong" if r.random() < 1 - inputs.hint_share else "medium"
        weight = _wt(r)
        checks.append(PassDraw(weight, p, strength, i >= n_checks - n_past, r.random() < inputs.level_up_chance))
    return checks, [_wt(r) for _ in range(n_reviews)]


@dataclass
class Result:
    kind: str
    days: int
    daily_points: list = field(default_factory=list)
    daily_checks: list = field(default_factory=list)
    daily_check_points: list = field(default_factory=list)
    comeback_days: list = field(default_factory=list)
    warm_days: list = field(default_factory=list)
    lifetime: list = field(default_factory=list)
    wallet_packs: list = field(default_factory=list)  # day of each pack bought

    def total(self) -> int:
        return sum(self.daily_points)

    def checks(self) -> int:
        return sum(self.daily_checks)

    def per_week(self) -> float:
        return self.total() / (self.days / 7)

    def per_check(self) -> float:
        return self.total() / self.checks() if self.checks() else 0.0

    def tier_day(self, rules, tier: int = DEFAULT.max_tier) -> int | None:
        return next((day for day, total in enumerate(self.lifetime, 1) if rules.tier(total) >= tier), None)


def simulate(
    kind: str,
    seed: int,
    rules=None,
    days: int = DAYS,
    *,
    inputs: AssumptionInputs = DEFAULT_INPUTS,
    comeback_rule: ComebackRule = ComebackRule.DAY_DIFFERENCE,
) -> Result:
    if rules is not None and hasattr(rules, "simulate"):
        if comeback_rule is not ComebackRule.DAY_DIFFERENCE:
            raise ValueError("CMB-01 overrides apply only to the PRD reference")
        return rules.simulate(kind, seed, days, inputs=inputs)
    rules = rules or PrdReference()
    res = Result(kind, days)
    proof_days: list = []
    last_m = 1.0
    warm_left = 0
    frozen = 1.0
    last_comeback = -999
    level_n = 0
    checks_total = 0
    life = 0
    wallet = 0
    last_pack_week = -1
    for day in range(1, days + 1):
        checks, reviews = activity(kind, seed, day, inputs)
        pts = cpts = 0
        if checks or reviews:
            window = sum(1 for d in proof_days if d >= day - 6) + 1
            m = rules.momentum(window)
            if proof_days:
                gaps = [b - a for a, b in zip(proof_days, proof_days[1:])]
                gap = day - proof_days[-1]
                if comeback_rule.reached(rules, gap, gaps) and day - last_comeback >= DEFAULT.comeback_once_in_days:
                    last_comeback = day
                    warm_left = rules.warm_start_days()
                    frozen = last_m
                    res.comeback_days.append(day)
                    pts += rules.comeback_bonus(gap)
            if warm_left > 0:
                m = frozen
                warm_left -= 1
                res.warm_days.append(day)
            for check in checks:
                cpts += rules.check_points(check.weight, check.probability, check.strength, m, check.past_stop)
                checks_total += 1
                if check.level_up:
                    pts += rules.level_up_points(level_n)
                    level_n += 1
                if checks_total % 60 == 0:
                    pts += rules.milestone_points()
            for weight in reviews:
                pts += rules.review_points(weight)
            if reviews:
                pts += rules.deck_finished_points()
            pts += cpts
            proof_days.append(day)
            last_m = m
        life += pts
        wallet += pts
        week = (day - 1) // 7
        if kind == "light" and wallet >= DEFAULT.bronze_pack_price and week != last_pack_week:
            wallet -= DEFAULT.bronze_pack_price
            last_pack_week = week
            res.wallet_packs.append(day)
        res.daily_points.append(pts)
        res.daily_checks.append(len(checks))
        res.daily_check_points.append(cpts)
        res.lifetime.append(life)
    return res
