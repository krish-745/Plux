"""Derive skill_state from evidence. Deterministic; claims never count as mastery."""

from __future__ import annotations

from collections import defaultdict

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import CourseSkill, Evidence, SkillState

MASTERED = 0.7  # mastery at or above this is "mastered"
PASS = 0.4  # a course with a completion score at or above this counts as passed
CLAIM_MASTERY = 0.3  # a claim is recorded, labelled weak, never mastered


def passed_courses(session: Session, student_id: str) -> dict[str, int]:
    """Course code -> term it was passed in."""
    rows = session.scalars(
        select(Evidence)
        .where(Evidence.student_id == student_id, Evidence.kind == "course_completed")
        .order_by(Evidence.id)
    )
    return {e.course_code: e.term or 0 for e in rows if e.course_code and e.score >= PASS}


def recompute_skill_state(session: Session, student_id: str) -> dict[str, float]:
    course_skills: dict[str, list[str]] = defaultdict(list)
    for cs in session.scalars(select(CourseSkill).order_by(CourseSkill.course_code, CourseSkill.skill_id)):
        course_skills[cs.course_code].append(cs.skill_id)

    mastery: dict[str, float] = {}

    def bump(skill: str, value: float) -> None:
        mastery[skill] = max(mastery.get(skill, 0.0), value)

    evidence = session.scalars(
        select(Evidence).where(Evidence.student_id == student_id).order_by(Evidence.id)
    )
    for e in evidence:
        if e.kind in ("course_completed", "grade") and e.course_code and e.score >= PASS:
            for s in course_skills.get(e.course_code, []):
                bump(s, e.score)
        elif e.kind == "quiz" and e.skill_id:
            bump(e.skill_id, e.score)
        elif e.kind == "claim" and e.skill_id:
            bump(e.skill_id, min(e.score, CLAIM_MASTERY))

    session.execute(delete(SkillState).where(SkillState.student_id == student_id))
    for skill, m in sorted(mastery.items()):
        status = "mastered" if m >= MASTERED else "learning"
        session.add(SkillState(student_id=student_id, skill_id=skill, mastery=round(m, 4), status=status))
    session.flush()
    return mastery
