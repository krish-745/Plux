"""The skill state and its status rules (ARCHITECTURE.md 2 and 5.6). Pure functions.

    new -> practising        first observation that counts
    practising -> proven     cautious mastery >= proven_bar, >= proven_min_items different questions passed,
                             and the latest answer not a miss
    proven -> due            now >= due_at (worked out when read; the stored status stays "proven")
    due -> proven            the due review passed (FSRS sets a new due_at)
    due -> practising        the due review failed: passes are cleared, so proof starts again

Proven stays Proven until a due review fails. Time alone only makes a skill due.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from experiments.core_loop_final.planner import belief
from experiments.core_loop_final.planner.config import Config
from experiments.core_loop_final.planner.memory import MemoryState

NEW, PRACTISING, PROVEN, DUE = "new", "practising", "proven", "due"


@dataclass(frozen=True)
class SkillState:
    student_id: str
    skill_id: str
    theta: float
    var: float
    b_ref: float
    memory: MemoryState | None = None
    passed_items: tuple[str, ...] = ()
    last_was_miss: bool = False
    n_answers: int = 0
    status: str = NEW  # stored: new, practising or proven
    due_at: datetime | None = None
    prior_source: str = "none"
    updated_at: datetime | None = None
    follow_up_at: datetime | None = None
    review_session: str | None = None
    missed_items: tuple[str, ...] = ()
    memory_from_course: bool = False  # grade-seeded card still waiting for its first observed recall

    @property
    def next_check_at(self) -> datetime | None:
        return self.follow_up_at or self.due_at


def status_at(s: SkillState, now: datetime) -> str:
    if s.status == PROVEN and any(at is not None and now >= at for at in (s.due_at, s.follow_up_at)):
        return DUE
    return s.status


def meets_proof(s: SkillState, var_now: float, cfg: Config) -> bool:
    _, low = belief.mastery(s.theta, var_now, s.b_ref, cfg)
    return low >= cfg.proven_bar and len(s.passed_items) >= cfg.proven_min_items and not s.last_was_miss


def next_status(before: SkillState, after: SkillState, at: datetime, single_answer: bool, passed: bool,
                counted: bool, var_now: float, cfg: Config, proof_eligible: bool = True) -> tuple[str, bool]:
    """The stored status after one observation, and whether passes must be cleared (a failed due review).

    `before` is the state before the observation and `after` the state with the new ability, memory and passes.
    `single_answer`: one question answered (totals never prove a skill or settle a review). `counted`: w > 0."""
    if not counted:
        return before.status, False
    shown = status_at(before, at)
    if shown == DUE and single_answer:
        return (PROVEN, False) if passed else (PRACTISING, True)
    if before.status == PROVEN:
        return PROVEN, False
    if proof_eligible and meets_proof(after, var_now, cfg):
        return PROVEN, False
    return PRACTISING, False


def cleared(s: SkillState) -> SkillState:
    return replace(s, passed_items=())
