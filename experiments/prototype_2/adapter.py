"""Prototype 2's view of a skill, in prototype 1's SkillKTState shape (ARCHITECTURE.md 5.8).

So the T2 struggle and T4 divergence triggers and the planner can run unchanged. Prototype 1 counts time in days
from the run's start (`origin`). Field by field:

    p_mastery, lcb_25                 cautious mastery (what Proven is judged on)
    predicted_mean                    mastery
    alpha, beta                       a Beta with that mean whose strength grows as var shrinks (4 / var, at least 2),
                                      so p_grade_at_least keeps working
    conformal_ci_90                   the 90% band on theta, on the mastery scale
    proficiency_demonstrated,
    routine_unlocked                  status is proven or due
    elo_theta                         theta - b_ref (the ability above the skill's typical question)
    next_review_day                   due_at, in days from origin
"""

from __future__ import annotations

import math
from datetime import datetime

from experiments.prototype_1.schemas import SkillKTState
from experiments.prototype_2.belief import sigmoid
from experiments.prototype_2.engine import View
from experiments.prototype_2.mastery import DUE, PROVEN


def _days(at: datetime | None, origin: datetime) -> float | None:
    return None if at is None else (at - origin).total_seconds() / 86400


def to_kt_state(v: View, origin: datetime, domain: str = "STEM") -> SkillKTState:
    s = v.state
    tau = max(2.0, 4.0 / max(v.var, 1e-6))
    sd = math.sqrt(v.var)
    proven = v.status in (PROVEN, DUE)
    return SkillKTState(
        skill_id=v.skill_id, domain=domain,
        alpha=v.mastery * tau, beta=(1 - v.mastery) * tau,
        p_mastery=v.cautious, assessments_taken=v.n_answers,
        consecutive_misses=1 if s.last_was_miss else 0,
        last_timestamp_days=_days(s.updated_at, origin) or 0.0,
        predicted_mean=v.mastery, lcb_25=v.cautious,
        conformal_ci_90=(sigmoid(v.theta - 1.645 * sd - s.b_ref), sigmoid(v.theta + 1.645 * sd - s.b_ref)),
        routine_unlocked=proven, proficiency_demonstrated=proven,
        elo_theta=v.theta - s.b_ref, passed_items=list(v.passed_items),
        next_review_day=_days(v.due_at, origin),
    )
