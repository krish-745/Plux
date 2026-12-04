"""Placement and lapse checks inform planning independently of proof."""

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.normalizer import BASE_WEIGHTS
from experiments.prototype_1_3.schemas import Calibration, CheckBelief, EvidenceEvent, SkillKTState

CHECK_SIZE = 3
RESTART_DAYS = 14
FIRST_CHECK_ID = "onboarding"
RESTART_PREFIX = "restart:"

BELIEF_FIELDS = {"alpha", "beta", "p_mastery", "last_timestamp_days", "stability_days"}
PLANNING_FIELDS = {"alpha", "beta", "p_mastery", "predicted_mean", "lcb_25", "conformal_ci_90"}


def apply(state: SkillKTState, event: EvidenceEvent, calib: Calibration) -> SkillKTState:
    """Blend answers within this round with the practice prior, leaving practice state intact."""
    if state.proficiency_demonstrated:
        return state
    previous = state.check_belief
    same_round = previous is not None and previous.check_id == event.calibration_check
    basis = state.model_copy(update=previous.model_dump(include=BELIEF_FIELDS)) if same_round else state
    correct = event.raw_score >= 100
    # Untimed objective calibration uses the existing diagnostic weight and ability update.
    belief = kt.update_skill(basis, float(correct), BASE_WEIGHTS["diagnostic_quiz"],
                             event.item_id, event.timestamp_days, calib)
    return state.model_copy(update={"check_belief": CheckBelief(
        **belief.model_dump(include=BELIEF_FIELDS), check_id=event.calibration_check,
        needs_work=not correct or (same_round and previous.needs_work),
    )})


def project(state: SkillKTState, now: float | None, calib: Calibration) -> SkillKTState:
    practice = kt.project_state_at(state, now, calib) if now is not None else state
    check = state.check_belief
    if check is None or practice.proficiency_demonstrated:
        return practice
    calibrated = state.model_copy(update=check.model_dump(include=BELIEF_FIELDS))
    calibrated = kt.project_state_at(calibrated, now, calib) if now is not None else kt._gates(calibrated, calib)
    return practice.model_copy(update=calibrated.model_dump(include=PLANNING_FIELDS))
