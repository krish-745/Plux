"""Every constant the engine uses (ARCHITECTURE.md section 7, ONBOARDING.md 4.6). None is fitted yet.

A run reads one version from `cl_p2_config` (store.py), so every logged answer names the settings it ran with.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, fields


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
    attempt_evidence: bool = True
    retry_weight: float = 0.25
    retry_decay: float = 0.5
    choice_retry_factor: float = 0.5
    hint_factor: float = 0.7  # w *= hint_factor ** hints
    step_hint_factor: float = 0.4
    assisted_follow_up_hours: float = 24.0
    slow_ratio: float = 1.5  # time / expected above this starts to lower w
    slow_gamma: float = 0.10
    time_factor_floor: float = 0.3
    rapid_ratio: float = 0.15  # time / expected below this, and wrong: a random click, w = 0
    fast_ratio: float = 0.5  # right, this fast, on a question above theta: FSRS grade Easy

    # legacy prior (5.3 before ONBOARDING.md 4): used only when prior_mode = "legacy" (the evaluation's baseline arm)
    grade_mid_weight: float = 0.5  # theta0 = logit(grade_mid_weight * g + grade_mid_offset) + b_ref
    grade_mid_offset: float = 0.375
    var_grade: float = 0.55
    var_grade_per_day: float = 0.002
    var_prereq: float = 1.2
    var_max: float = 1.0  # the fog ceiling everywhere; equals sigma_pop ** 2 (ONBOARDING.md 4.2)

    # the starting guess (ONBOARDING.md 4): a typical-student start plus precision-weighted pulls
    prior_mode: str = "combined"  # combined | strongest (one source only) | legacy (the old if-else)
    mu_pop: float = 0.0  # typical relative ability (theta - b_ref)
    sigma_pop: float = 1.0  # how much students differ on a skill
    var_floor_prior: float = 0.35  # no mix of sources is surer than about one strong test
    rho_grade: float = 0.5  # how well a course grade predicts a skill the course teaches fully
    depth_default: float = 1.0  # how deeply a course teaches a skill; the graph has no depth yet
    grade_mean: float = 0.70  # grade spread when a course's own spread is unknown: z = (g - mean) / sd
    grade_sd: float = 0.15
    z_max: float = 2.5
    z_pass: float = 0.2  # mean z of students who passed (about a 90% pass rate)
    z_pass_var: float = 0.8  # spread of z among passers
    pi_taken: float = 0.9  # chance an earlier compulsory course was really passed
    rho_pre_down: float = 0.6  # a weak tested prerequisite pulls down firmly ...
    rho_pre_up: float = 0.2  # ... a strong one pulls up gently
    rho_spread_up: float = 0.4  # onboarding spreading (6.1): a right answer credits untested prerequisites
    rho_spread_down: float = 0.4  # a miss or "haven't covered" lowers untested skills built on it
    spread_fade: float = 0.5  # per hop beyond the first
    spread_hops: int = 3
    self_n0: float = 5.0  # the student's own level (4.7): pseudo-precision held at mu_pop
    rho_self_area: float = 0.5
    rho_self_all: float = 0.3
    claims_pull: bool = False  # claims order the diagnostic only, until the product lead says they may pull
    claim_confident_mu: float = 0.5
    claim_confident_var: float = 0.9
    claim_rusty_mu: float = 0.0
    claim_rusty_var: float = 0.8
    claim_never_mu: float = -1.0
    claim_never_var: float = 0.5
    course_memory_mult: float = 1.0  # a course counts like this many reviews (stability multiplier)
    grade_easy: float = 0.85  # course grade at or above: the course memory starts at Easy
    grade_good: float = 0.60  # at or above: Good; below: Hard

    # the diagnostic (ONBOARDING.md 5)
    diag_max_questions: int = 12
    diag_max_seconds: float = 600.0
    diag_per_area: int = 2
    diag_stop_var: float = 0.65
    diag_formats: str = "mcq,msq,short,numeric"
    diag_prereq_hops: int = 2
    diag_prereq_weight: float = 0.5  # a prerequisite's goal weight: this times its dependent's, per hop

    # the skill map (ONBOARDING.md 7.1)
    known_cautious: float = 0.70  # Probably known: cautious mastery at or above, not Proven

    # the nightly prior fit (ONBOARDING.md 4.6)
    prior_fit_min_first: int = 200  # first real answers needed before a fit runs
    prior_fit_held_out_share: float = 0.25
    prior_fit_min_gain: float = 0.002  # held-out log loss must improve by at least this

    # ability update (5.4)
    process_noise: float = 0.030  # added to var before every answer
    newton_steps: int = 3
    max_step: float = 0.60  # largest theta change from one answer

    # memory (5.5)
    forget_kappa: float = 0.45  # var_eff = var + forget_kappa * (1 - R)
    forget_theta_beta: float = 0.85  # theta attenuation under forgetting: theta - beta * (1 - R)
    marginalize_var: bool = True  # probit-normal marginalization in predictive p_right & mastery
    desired_retention: float = 0.86

    # status (5.6)
    a_ref: float = 1.0
    lcb_z: float = 0.674  # 75% one-sided
    proven_bar: float = 0.81
    proven_min_items: int = 3

    # question calibration (12)
    item_var0: float = 1.0  # how unsure an AI-rated starting difficulty is
    item_newton_steps: int = 5
    item_max_shift: float = 1.5  # largest change to one question's difficulty in one batch

    # tuner (5.7)
    tune_min_reviews: int = 1000
    tune_held_out_share: float = 0.25

    # Optional shared item parameters. Missing formats keep their original defaults.
    a_by_format: dict[str, float] = field(default_factory=dict)
    guess_odds_by_format: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("a_by_format", "guess_odds_by_format"):
            for fmt, value in getattr(self, name).items():
                if not fmt or not math.isfinite(value) or value <= 0.0:
                    raise ValueError(f"{name} needs a positive finite value for each question format")

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict) -> Config:
        known = {f.name for f in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        # Archived configs predate attempt-aware evidence. Keep their replay semantics.
        return cls(**{"attempt_evidence": False, **data})
