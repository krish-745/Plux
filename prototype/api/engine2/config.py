"""Every constant the engine uses (ARCHITECTURE.md section 7). None is fitted yet.

A run reads one version from `p2_config` (store.py), so every logged answer names the settings it ran with.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields


@dataclass(frozen=True)
class Config:
    # question parameters (5.1)
    diff_mid: float = 5.5  # b = (difficulty - diff_mid) / diff_scale
    diff_scale: float = 1.5
    a_default: float = 1.0
    c_msq: float = 0.10
    c_open: float = 0.02  # numeric, short, long, proof, code
    c_mcq_default: float = 0.25  # an MCQ with no stored options

    # evidence (5.2)
    hint_factor: float = 0.7  # w *= hint_factor ** hints
    slow_ratio: float = 1.5  # time / expected above this starts to lower w
    slow_gamma: float = 0.10
    time_factor_floor: float = 0.3
    rapid_ratio: float = 0.15  # time / expected below this, and wrong: a random click, w = 0
    fast_ratio: float = 0.5  # right, this fast, on a question above theta: FSRS grade Easy

    # prior (5.3)
    grade_mid_weight: float = 0.5  # theta0 = logit(grade_mid_weight * g + grade_mid_offset) + b_ref
    grade_mid_offset: float = 0.375
    var_grade: float = 0.55
    var_grade_per_day: float = 0.002
    var_prereq: float = 1.2
    var_max: float = 1.5

    # ability update (5.4)
    process_noise: float = 0.045  # added to var before every answer
    newton_steps: int = 3
    max_step: float = 2.0  # largest theta change from one answer

    # memory (5.5)
    forget_kappa: float = 1.0  # var_eff = var + forget_kappa * (1 - R)
    desired_retention: float = 0.90

    # status (5.6)
    a_ref: float = 1.0
    lcb_z: float = 0.674  # 75% one-sided
    proven_bar: float = 0.80
    proven_min_items: int = 2
    practice_units: bool = True

    # question calibration (12)
    item_var0: float = 1.0  # how unsure an AI-rated starting difficulty is
    item_newton_steps: int = 5
    item_max_shift: float = 1.5  # largest change to one question's difficulty in one batch

    # tuner (5.7)
    tune_min_reviews: int = 1000
    tune_held_out_share: float = 0.25

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict) -> Config:
        known = {f.name for f in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        return cls(**data)
