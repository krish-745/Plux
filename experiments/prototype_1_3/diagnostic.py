"""Placement and lapse checks inform planning independently of proof."""

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.normalizer import BASE_WEIGHTS
from experiments.prototype_1_3.schemas import Calibration, CheckBelief, EvidenceEvent, SkillKTState

CHECK_SIZE = 3
RESTART_DAYS = 14
FIRST_CHECK_ID = "onboarding"
PROFILE_CHECK_ID = "profile_diagnostic"  # an earlier diagnostic carried by a seed profile: prior evidence
RESTART_PREFIX = "restart:"


def _live_bar() -> float:
    """The score bar a live check must reach to prove a topic: CoreLoop's S2 mastery bar at its configured cut (0.75)."""
    from experiments.core_loop_final.config import LoopConfig
    from experiments.core_loop_final.mastery import _CUT_PARAMS

    return float(_CUT_PARAMS[LoopConfig().mastery_cut]["bar"])


DIAGNOSTIC_PROOF = "diagnostic"  # SkillKTState.proof_source for a topic proven by an earlier diagnostic
PROVE_BAR = _live_bar()  # a strong-source diagnostic at or above this proves the topic, labelled as from the diagnostic


def proves(score: float | None) -> bool:
    return score is not None and score >= PROVE_BAR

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
    if (state.proof_source == DIAGNOSTIC_PROOF and state.proficiency_demonstrated
            and not practice.proficiency_demonstrated):
        # the projection re-runs the proof gates, which see no passed items for a diagnostic proof: keep it
        practice = practice.model_copy(update={"proficiency_demonstrated": True})
    check = state.check_belief
    if check is None or practice.proficiency_demonstrated:
        return practice
    calibrated = state.model_copy(update=check.model_dump(include=BELIEF_FIELDS))
    calibrated = kt.project_state_at(calibrated, now, calib) if now is not None else kt._gates(calibrated, calib)
    return practice.model_copy(update=calibrated.model_dump(include=PLANNING_FIELDS))


def apply_prior(state: SkillKTState, score: float, calib: Calibration, check_id: str = PROFILE_CHECK_ID) -> SkillKTState:
    """An earlier diagnostic score in [0, 1] as one calibration round of CHECK_SIZE answers, correct ones first:
    round(score x CHECK_SIZE) right. Deterministic; informs planning like a placement check. Proof from a strong
    diagnostic is set separately (event_store.topic_prior, `proves`)."""
    right = round(max(0.0, min(1.0, score)) * CHECK_SIZE)
    for k in range(CHECK_SIZE):
        event = EvidenceEvent(event_id=0, student_id="", node_id=state.skill_id, item_id=f"{check_id}:{state.skill_id}:{k}",
                              signal_type="diagnostic_quiz", raw_score=100.0 if k < right else 0.0,
                              timestamp_days=0.0, calibration_check=check_id)
        state = apply(state, event, calib)
    return state
