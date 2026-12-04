"""ECO-13: every number of docs/prd_v2/03d section 2 as one frozen set of levers, with the PRD defaults.
All of them are [untested] in the PRD until the economy sim (ECO-14) passes."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class EconomyConfig:
    # ECO-08
    base: int = 10
    weights: tuple = (("core", 3), ("support", 2), ("stretch", 1))
    p_min: float = 0.2
    p_max: float = 0.95
    strengths: tuple = (("strong", 1.0), ("medium", 0.5), ("shown", 0.0))
    momentum_step: float = 0.1
    momentum_max: float = 1.4
    momentum_window_days: int = 7
    # ECO-09
    review_per_weight: int = 5
    deck_finished: int = 10
    level_ups: tuple = (25, 60, 120)
    milestone: int = 200
    # ECO-10
    past_stop_factor: float = 0.5
    # CMB-01
    lapse_plus: int = 2
    lapse_min: int = 3
    lapse_max: int = 10
    lapse_gap_window: int = 10  # last 10 proof-days
    lapse_min_gaps: int = 5
    week_target: int = 4  # ECO-04 default
    # CMB-02
    warm_start_days: int = 3
    comeback_once_in_days: int = 7
    # ECO-12
    tier_base: int = 100
    max_tier: int = 10
    # ECO-02
    bronze_pack_price: int = 150
    # ECO-14 targets
    steady_week_target: int = 1000
    steady_week_tolerance: float = 0.30
    tier10_day_min: int = 55
    tier10_day_max: int = 80
    pack_every_days_max: int = 14

    def weight(self, name: str) -> int:
        return dict(self.weights)[name]

    def strength(self, name: str) -> float:
        return dict(self.strengths)[name]

    def hash(self) -> str:
        blob = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()[:16]


DEFAULT = EconomyConfig()

# ENGINE replay only. Use DLY-05's roughly weekly challenge cadence as a
# completion assumption for the optional deck, alongside ECO-09's awards.
ENGINE_CHALLENGE_DAYS_PER_WEEK = 1
