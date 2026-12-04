"""The PRD reference rules (docs/prd_v2/03d section 2: ECO-08, 09, 10, 12, CMB-01, CMB-02).

This is a re-implementation of the PRD text, NOT the engine's own T166 code. The sim takes any object with the same
methods as `PrdReference`, so the engine's code can be swapped in once it lands. The receipt names the rules used.
"""
from __future__ import annotations

import math
from enum import Enum

from evals.economy.config import DEFAULT, EconomyConfig


class ComebackRule(Enum):
    DAY_DIFFERENCE = "day-difference"
    MISSED_DAYS = "missed-days"
    STRICT = "strict"

    def lapse_line(self, rules, day_gaps: list[int]) -> int:
        if self is ComebackRule.MISSED_DAYS:
            day_gaps = [gap - 1 for gap in day_gaps]
        return rules.lapse_line(day_gaps)

    def reached(self, rules, day_gap: int, history: list[int]) -> bool:
        line = self.lapse_line(rules, history)
        if self is ComebackRule.STRICT:
            return day_gap > line
        if self is ComebackRule.MISSED_DAYS:
            return day_gap - 1 >= line
        return day_gap >= line


class PrdReference:
    name = "PRD reference (docs/prd_v2/03d s2, not the engine's T166 code)"

    def __init__(self, cfg: EconomyConfig = DEFAULT):
        self.cfg = cfg

    def momentum(self, proof_days_in_window: int) -> float:
        """1 + 0.1 x (proof-days in the last 7, minus 1), at most 1.4. Today counts once it has a proof."""
        c = self.cfg
        return min(c.momentum_max, round(1 + c.momentum_step * (max(proof_days_in_window, 1) - 1), 10))

    def check_points(self, weight: str, p: float, strength: str, momentum: float, past_stop: bool = False) -> int:
        c = self.cfg
        p = min(c.p_max, max(c.p_min, p))
        pts = c.base * c.weight(weight) * (2 - p) * c.strength(strength) * momentum
        if past_stop:
            pts *= c.past_stop_factor
        return round(pts)

    def review_points(self, weight: str, past_stop: bool = False) -> int:
        pts = self.cfg.review_per_weight * self.cfg.weight(weight)
        return round(pts * (self.cfg.past_stop_factor if past_stop else 1))

    def deck_finished_points(self) -> int:
        return self.cfg.deck_finished

    def level_up_points(self, n: int) -> int:
        lv = self.cfg.level_ups
        return lv[n % len(lv)]

    def milestone_points(self) -> int:
        return self.cfg.milestone

    def lapse_line(self, gaps: list) -> int:
        """CMB-01. `gaps` = day gaps between the student's proof-days (oldest first); only the last 10 proof-days count."""
        c = self.cfg
        gaps = gaps[-(c.lapse_gap_window - 1):]
        if len(gaps) < c.lapse_min_gaps:
            line = math.ceil(7 / c.week_target) + c.lapse_plus
        else:
            line = sorted(gaps, reverse=True)[1] + c.lapse_plus  # second-longest
        return min(c.lapse_max, max(c.lapse_min, line))

    def comeback_bonus(self, gap: int = 0) -> int:
        """CMB-02: a comeback pays no points and no pack charge."""
        return 0

    def warm_start_days(self) -> int:
        return self.cfg.warm_start_days

    def tier(self, lifetime: int) -> int:
        """ECO-12: tier n needs 100 x n^2 in all, up to tier 10 (stars after that are not tiers)."""
        n = math.isqrt(max(lifetime, 0) // self.cfg.tier_base)
        return min(n, self.cfg.max_tier)
