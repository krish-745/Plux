"""Alternative belief updates for the five findings in the saturation audit (an experiment, stream 5; T010 A1 and A2).

One generic update, switched by a `Config`, so each approach is a named variant that can run alone:

- V0 baseline: `kt_engine` as it is, rebuilt from the same flags (a test proves they are equal).
- V1 powerlaw: power-law forgetting with stability; (alpha, beta) and P(L) are pulled toward a weak prior together.
  Fixes: proportional scaling that cannot lower the mean; the 0.90 cap at 53 days; buckets and P(L) disagreeing.
- V2 powerlaw_project: V1, plus a read-time projection of an idle student's state (no decay shows until the next
  event otherwise).
- V3 scaled_transit: P_TRANSIT scaled by the score and the evidence weight. Fixes: P(L) cannot fall below 0.15.
- V4 weighted_prior: coverage-weighted mean of course grades, not the best grade. Fixes: a weak grade is masked.
- V5 symmetric: no +0.05 added to alpha on every event. Fixes: an upward drift even on a miss.
- V6 all: V1 + V2 + V3 + V4 + V5.
- V7 floor_decay: forgetting that lowers the mean toward a retained floor (exponential, with a half-life), applied at
  every update and at read time. V0 never lowers the mean (it scales alpha and beta together), V1/V2/V6 pull toward the
  starting prior at a 30-day stability, so none of them follows a student who forgets toward a floor.

Not a variant: `app/student_state.py` (the `max` ratchet) stays untouched as the baseline for T010. `appmax_estimate`
below reimplements its rule only so the benchmark can show it beside the others.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, SkillKTState, StudentProfile
from experiments.prototype_1_3.stats import beta_logpdf, clip, logit, sigmoid

PRIOR_TAU = 2.0  # weight of the weak prior that idle time pulls toward
UNLEARNED_P = 0.20  # P(L) that idle time pulls toward
PRIOR_MEAN_CAP = 0.50  # an idle skill drifts toward min(its starting mean, this)
GAMMA = 19.0 / 81.0  # FSRS power-law constant
STABILITY_MIN, STABILITY_MAX = 14.0, 365.0
PASS_Y, FAIL_Y = 0.70, 0.50


@dataclass(frozen=True)
class Config:
    name: str
    forgetting: str = "baseline"  # baseline | powerlaw | floor
    project: bool = False  # read-time projection of idle state (needs powerlaw)
    transit: str = "constant"  # constant | scaled
    prior: str = "max"  # max | weighted
    alpha_floor: bool = True  # baseline adds ALPHA_FLOOR to alpha on every event
    floor: float = 0.30  # forgetting "floor": the mean an idle skill decays toward ...
    half_life_days: float = 60.0  # ... and how fast. Calibrated to sim-1 (real_run.TRUTH_FLOOR, --forget-h 60); refit with A1


VARIANTS: dict[str, Config] = {
    c.name: c
    for c in (
        Config("V0_baseline"),
        Config("V1_powerlaw", forgetting="powerlaw"),
        Config("V2_powerlaw_project", forgetting="powerlaw", project=True),
        Config("V3_scaled_transit", transit="scaled"),
        Config("V4_weighted_prior", prior="weighted"),
        Config("V5_symmetric", alpha_floor=False),
        Config("V6_all", forgetting="powerlaw", project=True, transit="scaled", prior="weighted", alpha_floor=False),
        Config("V7_floor_decay", forgetting="floor", project=True),
    )
}


def retrievability(delta_days: float, stability_days: float) -> float:
    """FSRS power-law retrievability: 1 at no gap, falling smoothly, never a cliff."""
    if delta_days <= 0.0:
        return 1.0
    return (1.0 + GAMMA * delta_days / max(1.0, stability_days)) ** -0.5


def _pull(s: SkillKTState, r: float) -> tuple[float, float, float]:
    """(alpha, beta, P(L)) after idle time with retrievability r, pulled toward the weak prior."""
    a0, b0 = PRIOR_TAU * s.prior_mean, PRIOR_TAU * (1.0 - s.prior_mean)
    return (
        r * s.alpha + (1.0 - r) * a0,
        r * s.beta + (1.0 - r) * b0,
        r * s.p_mastery + (1.0 - r) * UNLEARNED_P,
    )


def _decay_to_floor(cfg: Config, s: SkillKTState, dt: float) -> tuple[float, float, float]:
    """(alpha, beta, P(L)) after dt idle days: the mean falls toward cfg.floor, the strength toward the weak prior."""
    r = 0.5 ** (max(0.0, dt) / cfg.half_life_days)
    n = s.alpha + s.beta
    m = s.alpha / n
    m2 = cfg.floor + (m - cfg.floor) * r if m > cfg.floor else m
    n2 = r * n + (1.0 - r) * PRIOR_TAU
    return m2 * n2, (1.0 - m2) * n2, r * s.p_mastery + (1.0 - r) * UNLEARNED_P


def init_skill(
    cfg: Config,
    skill_id: str,
    calib: Calibration,
    profile: StudentProfile | None = None,
    course_grade: float | None = None,
    domain: str = "STEM",
) -> SkillKTState:
    s = _ORIG["init_skill"](skill_id, calib, profile, course_grade, domain)
    if cfg.forgetting == "powerlaw":
        s.prior_mean = min(s.alpha / (s.alpha + s.beta), PRIOR_MEAN_CAP)
        s.stability_days = 30.0
    return s


def update_skill(
    cfg: Config, state: SkillKTState, y_eff: float, w: float, item_id: str | None, t_days: float, calib: Calibration,
    *, proof: AssessmentProof | None = None,
) -> SkillKTState:
    s = state.model_copy(deep=True)
    d_i = calib.item_difficulty.get(item_id, 0.0) if item_id else 0.0
    y_adj = sigmoid(logit(clip(y_eff)) - d_i)
    dt = max(0.0, t_days - s.last_timestamp_days)
    # B: forgetting since the last event
    if cfg.forgetting == "baseline":
        p_f = 1.0 - math.exp(-kt.FORGET_RATE * dt)
        g = max(kt.MIN_RETAIN, 1.0 - p_f)
        a_dec, b_dec, l_prior = g * s.alpha, g * s.beta, s.p_mastery * (1.0 - p_f)
    elif cfg.forgetting == "floor":
        a_dec, b_dec, l_prior = _decay_to_floor(cfg, s, dt)
    else:
        a_dec, b_dec, l_prior = _pull(s, retrievability(dt, s.stability_days))
    # C: grade buckets
    s.alpha = a_dec + w * y_adj + (kt.ALPHA_FLOOR if cfg.alpha_floor else 0.0)
    s.beta = b_dec + w * (1.0 - y_adj)
    # D: HMM mastery, tempered by the evidence weight
    kappa = clip(w / 3.0, 0.25, 1.5)
    log1 = kappa * beta_logpdf(y_adj, *kt.MASTERED)
    log0 = kappa * beta_logpdf(y_adj, *kt.UNMASTERED)
    if l_prior <= 0:
        post = 0.0
    elif l_prior >= 1:
        post = 1.0
    else:
        post = sigmoid(math.log(l_prior) + log1 - math.log(1.0 - l_prior) - log0)
    if cfg.transit == "constant":
        s.p_mastery = post + (1.0 - post) * kt.P_TRANSIT
    else:
        p_eff = kt.P_TRANSIT * y_adj * clip(w / 2.0, 0.5, 1.0)
        s.p_mastery = clip(post + (1.0 - post) * p_eff, 0.01, 0.99)
    if y_eff < kt.MISS_BELOW:
        s.consecutive_misses += 1
    elif y_eff >= kt.MISS_RESET_AT:
        s.consecutive_misses = 0
    # spaced-repetition effect on how long the memory lasts
    if cfg.forgetting == "powerlaw":
        if y_adj >= PASS_Y:
            s.stability_days = min(STABILITY_MAX, s.stability_days * (1.0 + 0.5 * y_adj))
        elif y_adj < FAIL_Y:
            s.stability_days = max(STABILITY_MIN, s.stability_days * 0.5)
    s.assessments_taken += 1
    s.last_y_eff = y_eff
    s.last_timestamp_days = max(s.last_timestamp_days, t_days)
    return kt.finish(s, state, y_eff, item_id, t_days, calib, proof=proof)


def project_state_at(cfg: Config, state: SkillKTState, current_days: float, calib: Calibration) -> SkillKTState:
    """What the planner should believe on `current_days`, without a new event. Pure: the stored state is not changed.
    Without projection (every variant but V2, V6 and V7) the stored belief is returned as it is."""
    if not cfg.project or cfg.forgetting == "baseline":
        return state
    dt = max(0.0, current_days - state.last_timestamp_days)
    s = state.model_copy(deep=True)
    if cfg.forgetting == "floor":
        s.alpha, s.beta, s.p_mastery = _decay_to_floor(cfg, s, dt)
    else:
        s.alpha, s.beta, s.p_mastery = _pull(s, retrievability(dt, s.stability_days))
    projected = kt._gates(s, calib)
    if kt.settings.ACTIVE["proof_rule"] == "trusted_fast_elo":
        projected.proficiency_demonstrated = state.proficiency_demonstrated
    return projected


def combine_grades(cfg: Config, pairs: list[tuple[float, float]]) -> float:
    if cfg.prior == "max":
        return max(g for g, _ in pairs)
    total = sum(c for _, c in pairs)
    return sum(g * c for g, c in pairs) / total if total > 0 else sum(g for g, _ in pairs) / len(pairs)


def appmax_estimate(scores: list[float]) -> float:
    """`app/student_state.py`'s rule, for the benchmark only: mastery is the best score ever seen."""
    return max(scores, default=0.0)


_ORIG = {
    "init_skill": kt.init_skill,
    "update_skill": kt.update_skill,
    "combine_grades": kt.combine_grades,
    "project_state_at": kt.project_state_at,
}


@contextmanager
def installed(cfg: Config) -> Iterator[Config]:
    """Run the whole pipeline (store, triggers, T4 what-ifs) on a variant, then put the baseline back."""
    kt.init_skill = lambda *a, **k: init_skill(cfg, *a, **k)
    kt.update_skill = lambda *a, **k: update_skill(cfg, *a, **k)
    kt.combine_grades = lambda pairs: combine_grades(cfg, pairs)
    kt.project_state_at = lambda state, day, calib: project_state_at(cfg, state, day, calib)
    try:
        yield cfg
    finally:
        for name, fn in _ORIG.items():
            setattr(kt, name, fn)
