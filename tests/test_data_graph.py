from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import make_engine
from app.graph.store import GraphStore, mastered_skills
from app.models import Course, Goal, Skill, SkillState
from app.seed import reset
from tests.conftest import SEED


def test_sample_seed_sizes(session: Session) -> None:
    assert session.scalar(select(func.count()).select_from(Course)) >= 12
    macro = session.scalar(select(func.count()).select_from(Skill).where(Skill.level == "macro"))
    assert macro >= 40
    assert "G-SDE" in set(session.scalars(select(Goal.id)))


def test_reset_is_deterministic(tmp_path: Path) -> None:
    dumps = []
    for i in range(2):
        engine = make_engine(f"sqlite:///{tmp_path / f'r{i}.db'}")
        reset(engine, SEED)
        reset(engine, SEED)  # reset over a populated database works too
        with Session(engine) as s:
            rows = s.execute(select(SkillState).order_by(SkillState.student_id, SkillState.skill_id))
            dumps.append([(r.student_id, r.skill_id, r.mastery, r.status) for (r,) in rows])
    assert dumps[0] == dumps[1] and dumps[0]


def test_claims_never_master(session: Session) -> None:
    assert "S-SQL" not in mastered_skills(session, "stu-a")  # only claimed
    assert "S-API" in mastered_skills(session, "stu-a")  # quiz 0.85


def test_graph_helpers(graph: GraphStore, session: Session) -> None:
    assert graph.skills_for_course("CS201") == {"S-GRAPH", "S-DP", "S-GREEDY", "S-COMPLEX"}
    assert graph.skills_for_goal("G-SDE")["S-INTERVIEW"] == 5
    assert graph.course_prereq_closure("CS304") == {"CS203", "CS204", "CS102", "CS101"}
    assert graph.course_prereq_closure("CS101") == frozenset()
    gap = graph.gap(mastered_skills(session, "stu-a"), "G-SDE")
    assert "S-ARR" in gap  # a passing CS102 grade is not assessment evidence
    assert "S-GRAPH" in gap and "S-API" not in gap


def test_course_prereqs_separate_from_skill_order(graph: GraphStore) -> None:
    kinds = {d["kind"] for _, _, d in graph.g.edges(data=True)}
    assert {"requires", "needs", "teaches", "wants", "part_of"} <= kinds
    for u, v, d in graph.g.edges(data=True):
        if d["kind"] == "requires":
            assert u.startswith("course:") and v.startswith("course:")
        if d["kind"] == "needs":
            assert u.startswith("skill:") and v.startswith("skill:")
