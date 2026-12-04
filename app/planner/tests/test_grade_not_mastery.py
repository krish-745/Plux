import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import PlanRequest
from app.graph.store import GraphStore, mastered_skills
from app.models import Evidence, SkillState
from app.planner.problem import build_problem
from app.student_state import passed_courses, recompute_skill_state
from app.validator.check import load_facts

STUDENT = "stu-a"
COURSE = "CS102"
SKILL = "S-ARR"
REQUEST = PlanRequest(student_id=STUDENT, goal_ids=["G-SDE"])


@pytest.mark.parametrize("kind", ["grade", "course_completed"])
@pytest.mark.parametrize("score", [0.70, 0.701, 1.0])
def test_transcript_scores_never_rebuild_as_mastery(session: Session, kind, score):
    completion = session.scalars(
        select(Evidence).where(
            Evidence.student_id == STUDENT,
            Evidence.course_code == COURSE,
            Evidence.kind == "course_completed",
        )
    ).one()
    if kind == "course_completed":
        completion.score = score
    else:
        completion.score = 0.4
        session.add(Evidence(student_id=STUDENT, course_code=COURSE, kind=kind, term=2, score=score))
    session.flush()
    recompute_skill_state(session, STUDENT)

    mastered = mastered_skills(session, STUDENT)
    assert SKILL not in mastered
    assert "S-API" in mastered  # the student's quiz still counts
    assert COURSE in passed_courses(session, STUDENT)


def test_planner_and_validator_ignore_old_grade_mastery_rows(session: Session, graph: GraphStore):
    # Simulate a cache row written by the old grade-as-mastery reducer.
    session.merge(SkillState(student_id=STUDENT, skill_id=SKILL, mastery=1.0, status="mastered"))
    session.flush()

    problem = build_problem(session, graph, REQUEST)
    facts = load_facts(session, STUDENT)
    assert SKILL in problem.gap("G-SDE")
    assert SKILL not in facts.mastered
    assert "S-API" in problem.mastered and "S-API" in facts.mastered
    assert COURSE in problem.completed and COURSE in facts.passed
