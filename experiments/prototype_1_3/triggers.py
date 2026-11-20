"""Module 7: the trigger switchboard. Maps a state change or a command to trigger codes, by priority."""

from __future__ import annotations

from dataclasses import dataclass, field

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.graph import Goal
from experiments.prototype_1_3.schemas import EvidenceEvent, SkillKTState

T1 = "T1_FAST_FORWARD_SKIP"
T2 = "T2_MICRO_STRUGGLE"
T3 = "T3_COMPLETED_UNVERIFIED"
T4 = "T4_INTEREST_EVIDENCE_DIVERGENCE"
T5 = "T5_STUDENT_OVERRIDE"
T6 = "T6_GOAL_SWITCH"
T7 = "T7_ADMIN_EDIT"
PRIORITY = [T7, T6, T5, T2, T3, T1, T4]
MICRO = {T1, T2, T3}
MACRO = {T4, T5, T6, T7}

STRUGGLE_STREAK = 2
STRUGGLE_Y = 0.50
STRUGGLE_P = 0.60
DIVERGENCE_N = 4
DIVERGENCE_P = 0.20


@dataclass
class Trigger:
    code: str
    node: str | None
    reason: str
    facts: dict = field(default_factory=dict)


def struggling(state: SkillKTState, y_eff: float | None) -> bool:
    """The T2 predicate, shared by live events and admin replays."""
    if y_eff is None:
        return False
    if settings.ACTIVE["struggle_rule"] == "wheel_spin":  # D017 pick 2
        return state.assessments_taken >= settings.WHEEL_SPIN_TRIES and not state.ever_run
    return state.consecutive_misses >= STRUGGLE_STREAK or (y_eff < STRUGGLE_Y and state.p_mastery < STRUGGLE_P)


def diverging(state: SkillKTState, required: float) -> bool:
    """The T4 predicate: enough results, and reaching the goal's level is unlikely on this evidence."""
    return state.assessments_taken >= DIVERGENCE_N and kt.p_grade_at_least(state, required) < DIVERGENCE_P


def detect_triggers(
    prev: SkillKTState, new: SkillKTState, event: EvidenceEvent, y_eff: float | None, goal: Goal
) -> list[Trigger]:
    k = event.node_id
    out = []
    if not prev.proficiency_demonstrated and new.proficiency_demonstrated:
        out.append(
            Trigger(
                T1,
                k,
                "proficiency demonstrated",
                {"p_mastery": new.p_mastery, "n": new.assessments_taken, "lcb_25": new.lcb_25},
            )
        )
    if struggling(new, y_eff):
        out.append(
            Trigger(
                T2,
                k,
                "wheel-spin"
                if settings.ACTIVE["struggle_rule"] == "wheel_spin"
                else "repeated miss"
                if new.consecutive_misses >= STRUGGLE_STREAK
                else "weak result",
                {"y_eff": y_eff, "p_mastery": new.p_mastery, "consecutive_misses": new.consecutive_misses},
            )
        )
    if event.signal_type == "module_completion" and not new.proficiency_demonstrated:
        out.append(
            Trigger(
                T3, k, "completed without demonstrated proficiency", {"lcb_25": new.lcb_25, "n": new.assessments_taken}
            )
        )
    if k in goal.targets and diverging(new, goal.targets[k]):
        out.append(
            Trigger(
                T4,
                k,
                "goal needs a level the evidence makes unlikely",
                {"p_reach": kt.p_grade_at_least(new, goal.targets[k]), "required": goal.targets[k], "goal": goal.id},
            )
        )
    return sorted(out, key=lambda t: PRIORITY.index(t.code))
