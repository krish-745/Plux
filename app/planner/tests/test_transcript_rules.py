"""T043: the plan follows the transcript. Offline: no LLM, no network. Dev students only (seed stu-a, stu-b)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import Infeasibility, PlanContent, PlanRequest, Weights
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.models import Course, Evidence, SkillState, Student
from app.planner import transcript_config as tc
from app.planner.conflicts import plan_or_explain
from app.planner.levers import set_study_time
from app.planner.model import all_groups
from app.planner.problem import build_problem
from app.planner.transcript import plan_study, replan_with_grades
from app.service import create_plan
from app.student_state import recompute_skill_state

REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])
PLANNER = Path(__file__).resolve().parent.parent


def set_grade(session: Session, sid: str, course: str, score: float) -> None:
    row = session.scalars(select(Evidence).where(
        Evidence.student_id == sid, Evidence.kind == "course_completed", Evidence.course_code == course)).one()
    row.score = score
    session.flush()
    recompute_skill_state(session, sid)


def blocks(study, term: int | None = None) -> dict[str, int]:
    return {b.course: b.minutes for t in study.terms if term in (None, t.term) for b in t.blocks}


def course_items(plan: PlanContent) -> list[tuple[int, str, str]]:
    return [(i.term, i.course_code, i.reason) for i in plan.items]


# --- twin: one prerequisite grade lowered or raised --------------------------------------------------


@pytest.fixture
def twins(engine, session: Session, graph: GraphStore):
    """MA101 (the only prerequisite of CS201) at a neutral, a low and a high grade. All three stay passed
    and mastered, so the solver sees the same problem and only the study layer can differ."""
    out = {}
    for name, score in (("base", 0.8), ("low", 0.72), ("high", 0.95)):
        set_grade(session, "stu-a", "MA101", score)
        out[name] = plan_study(session, graph, REQ)
    return out


def test_twin_lower_grade_means_more_time_and_a_refresh_step(twins) -> None:
    (plan_b, study_b), (plan_l, study_l) = twins["base"], twins["low"]
    assert course_items(plan_b) == course_items(plan_l)  # the solver's choice is the same
    assert blocks(study_l)["CS201"] > blocks(study_b)["CS201"]
    steps = [s for t in study_l.terms for s in t.steps if s.before == "CS201"]
    assert [s.source for s in steps] == ["MA101"] and steps[0].kind == "refresh" and steps[0].minutes > 0
    assert "MA101" in steps[0].reason
    assert not [s for t in study_b.terms for s in t.steps if s.before == "CS201"]


def test_twin_higher_grade_means_less_time_but_the_check_stays(twins) -> None:
    (plan_b, study_b), (plan_h, study_h) = twins["base"], twins["high"]
    assert course_items(plan_b) == course_items(plan_h)
    assert blocks(study_h)["CS201"] < blocks(study_b)["CS201"]
    steps = [s for t in study_h.terms for s in t.steps if s.before == "CS201"]
    assert [s.kind for s in steps] == ["check"] and steps[0].minutes > 0


def test_twin_leaves_every_other_block_unchanged(twins) -> None:
    for other in ("low", "high"):
        a, b = blocks(twins["base"][1]), blocks(twins[other][1])
        assert {c: m for c, m in a.items() if c != "CS201"} == {c: m for c, m in b.items() if c != "CS201"}
        base_steps = [(s.before, s.source) for t in twins["base"][1].terms for s in t.steps if s.before != "CS201"]
        other_steps = [(s.before, s.source) for t in twins[other][1].terms for s in t.steps if s.before != "CS201"]
        assert base_steps == other_steps


# --- CGPA near the floor ------------------------------------------------------------------------------


FLOOR = 7.0  # the student's own floor (CAL-07); courses open to them stay the same at 7.4 and at 9.0
WIDE = {"goal_ids": ["G-SDE", "G-MLE"], "weights": Weights(coverage=100, risk=0, time=0)}


def test_near_floor_gets_no_overload_and_fewer_electives(session: Session, graph: GraphStore) -> None:
    core = {c.code for c in session.scalars(select(Course)) if c.is_core}
    req = PlanRequest(student_id="stu-a", **WIDE)

    def per_term(plan: PlanContent) -> list[tuple[int, int]]:
        return [(t.credits, sum(1 for c in t.courses if c not in core)) for t in plan.terms]

    session.get(Student, "stu-a").cgpa = 9.0
    above = per_term(plan_study(session, graph, req, floor=FLOOR)[0])
    session.get(Student, "stu-a").cgpa = FLOOR + 0.4  # inside the margin
    near = per_term(plan_study(session, graph, req, floor=FLOOR)[0])
    assert max(c for c, _ in above) > tc.CONFIG.normal_load_credits  # the twin really does overload
    assert max(c for c, _ in near) <= tc.CONFIG.normal_load_credits
    assert max(e for _, e in near) <= tc.CONFIG.max_electives_near_floor
    assert sum(e for _, e in near) < sum(e for _, e in above)


def test_near_floor_cannot_be_asked_to_overload(session: Session, graph: GraphStore) -> None:
    wants = tc.CONFIG.normal_load_credits + 1
    req = REQ.model_copy(update={"rules": [RuleSpec(kind=RuleKind.min_credits_per_term, value=wants)]})
    session.get(Student, "stu-a").cgpa = 9.0
    assert isinstance(plan_study(session, graph, req, floor=FLOOR)[0], PlanContent)  # allowed above the floor
    session.get(Student, "stu-a").cgpa = FLOOR + 0.2
    res = plan_study(session, graph, req, floor=FLOOR)[0]
    assert isinstance(res, Infeasibility)
    assert any(c.kind == "headroom" for c in res.conflict)


def test_students_above_the_margin_are_untouched(session: Session, graph: GraphStore) -> None:
    # stu-b (6.4) is above floor + margin: the rule must not exist for it (existing plans stay the same).
    p = build_problem(session, graph, PlanRequest(student_id="stu-b", goal_ids=["G-SDE"]))
    assert not [g for g in all_groups(p) if g.kind == "headroom"]
    assert isinstance(plan_or_explain(session, graph, PlanRequest(student_id="stu-b", goal_ids=["G-SDE"])), PlanContent)


# --- replan at a semester boundary --------------------------------------------------------------------


def test_replan_from_a_changed_transcript_names_the_grade(session: Session, graph: GraphStore) -> None:
    v1 = create_plan(session, graph, REQ)
    old_study = plan_study(session, graph, v1.request)[1]
    v2, study_old, study_new = replan_with_grades(session, graph, v1.id, {"MA101": 0.5}, current_term=4)
    assert v2.version == 2 and v2.parent_id == v1.id
    assert study_new.version == study_old.version + 1 and study_new.parent_digest == study_old.digest()
    assert "MA101" in study_new.reason and "0.5" in study_new.reason
    assert any("MA101" in c for c in study_new.cards)
    assert study_old.digest() == old_study.digest()


# --- a grade is a hint, never proof -------------------------------------------------------------------


def test_no_grade_moves_a_card_to_proven(session: Session, graph: GraphStore) -> None:
    evidence_before = session.scalars(select(Evidence)).all().__len__()
    set_grade(session, "stu-a", "CS102", 0.99)
    expected = sorted((s.skill_id, s.mastery, s.status) for s in session.scalars(select(SkillState)))
    _, study = plan_study(session, graph, REQ)
    after = sorted((s.skill_id, s.mastery, s.status) for s in session.scalars(select(SkillState)))
    assert after == expected  # building the study layer wrote nothing
    assert session.scalars(select(Evidence)).all().__len__() == evidence_before
    text = study.model_dump_json().lower()
    assert "proven" not in text and "mastered" not in text
    assert any(s.kind == "check" for t in study.terms for s in t.steps)  # the check is still there


# --- no stray constants -----------------------------------------------------------------------------


WORDS = re.compile(r"cgpa|credit|grade|floor|headroom|overload|spi\b|backlog", re.I)


def test_no_cgpa_or_credit_constant_outside_the_config_row() -> None:
    bad = []
    for path in sorted(PLANNER.glob("*.py")):
        if path.name == "transcript_config.py":
            continue
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        lines = src.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                    and not isinstance(node.value, bool) and node.value not in (0, 1, -1, 2):
                line = lines[node.lineno - 1]
                if WORDS.search(line.split("#")[0]):
                    bad.append(f"{path.name}:{node.lineno}: {line.strip()}")
    assert not bad, "\n".join(bad)


# --- the study-time lever -------------------------------------------------------------------------


def test_halving_study_time_replans_and_scales_total_minutes(session: Session, graph: GraphStore) -> None:
    plan, v1 = plan_study(session, graph, REQ)
    v2 = set_study_time(v1, 0.5, edit="halve weekly study time")
    assert v2.version == v1.version + 1 and v2.parent_digest == v1.digest()
    for t1, t2 in zip(v1.terms, v2.terms, strict=True):
        assert t2.total_minutes == round(t1.total_minutes * 0.5)
        assert sum(b.minutes for b in t2.blocks) + sum(s.minutes for s in t2.steps) == t2.total_minutes
        # priorities kept: same ranking by weight, minutes never rise where weight falls
        order = sorted(t1.blocks, key=lambda b: (-b.minutes, b.course))
        halved = {b.course: b.minutes for b in t2.blocks}
        mins = [halved[b.course] for b in order]
        assert mins == sorted(mins, reverse=True)
        assert [b.course for b in t1.blocks] == [b.course for b in t2.blocks]
    assert "halve weekly study time" in v2.reason and "0.5" in v2.reason


def test_same_snapshot_same_edit_same_plan(session: Session, graph: GraphStore) -> None:
    a = set_study_time(plan_study(session, graph, REQ)[1], 0.5, edit="halve weekly study time")
    b = set_study_time(plan_study(session, graph, REQ)[1], 0.5, edit="halve weekly study time")
    assert a.digest() == b.digest() and a.model_dump_json() == b.model_dump_json()
    c = plan_study(session, graph, REQ)[0]
    assert c.digest() == plan_study(session, graph, REQ)[0].digest()
