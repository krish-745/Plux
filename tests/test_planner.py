"""Planner tests, written before the planner. They read raw seed facts directly to check results."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.domain import KeepItem, PlanContent, PlanRequest
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.planner.problem import build_problem
from app.planner.solve import solve

NO_8AM = RuleSpec(kind=RuleKind.no_class_before, hour=9)
SLOT_START = {"MWF-08": 8, "MWF-09": 9, "MWF-10": 10, "MWF-11": 11, "MWF-14": 14,
              "TT-08": 8, "TT-10": 10, "TT-12": 12, "TT-14": 14}


def plan(session: Session, graph: GraphStore, **kw: object) -> PlanContent:
    req = PlanRequest(**({"student_id": "stu-a", "goal_ids": ["G-SDE"], "horizon_terms": 4} | kw))
    out = solve(build_problem(session, graph, req))
    assert isinstance(out, PlanContent), out
    return out


def test_sde_plan_respects_rules(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph, rules=[NO_8AM])
    codes = [i.course_code for i in p.items]
    assert set(codes) <= set(graph.course_codes())
    assert len(codes) == len(set(codes))
    assert {"CS101", "MA101", "CS102"}.isdisjoint(codes)  # already passed
    assert "CS302" not in codes  # every skill already proven by quiz: tested out
    assert {"CS201", "MA201", "CS203"} <= set(codes)  # core
    assert all(i.timeslot is None or SLOT_START[i.timeslot] >= 9 for i in p.items)
    for t in p.terms:
        assert 6 <= t.credits <= 22 and t.weekly_hours <= 30
    algo = next(m for m in p.milestones if m.milestone_id == "MS-SDE-ALGO")
    assert algo.status == "met" and algo.deadline_term == 4
    term = {i.course_code: i.term for i in p.items}
    assert term[algo.met_by] <= 4
    assert "CS204" not in term  # only offered at 8am
    assert "8:00" in p.coverage[0].not_covered["S-TCPIP"]
    assert "needs CS204" in p.coverage[0].not_covered["S-DIST"]
    assert p.start_term == 3 and p.end_term == 6


def test_plan_is_deterministic(session: Session, graph: GraphStore) -> None:
    a = plan(session, graph, rules=[NO_8AM])
    b = plan(session, graph, rules=[NO_8AM])
    assert a.canonical() == b.canonical()


def test_prereqs_come_first(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph, goal_ids=["G-SDE", "G-MLE"])
    term = {i.course_code: i.term for i in p.items}
    for code, t in term.items():
        for pre, kind in graph.direct_prereqs(code):
            if pre in term:
                assert term[pre] < t if kind == "prereq" else term[pre] <= t


def test_low_cgpa_blocks_ml_and_says_why(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph, student_id="stu-b", goal_ids=["G-MLE"])
    assert "CS303" not in [i.course_code for i in p.items]
    cov = p.coverage[0]
    assert "S-ML" in cov.not_covered and "CGPA" in cov.not_covered["S-ML"]
    ms = next(m for m in p.milestones if m.milestone_id == "MS-MLE-ML")
    assert ms.status == "unreachable" and "CGPA" in ms.note


def test_items_explain_themselves(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph)
    for i in p.items:
        assert i.reason in {"goal", "core", "prerequisite", "required", "filler", "kept"}
        if i.reason == "goal":
            assert i.covers and "G-SDE" in i.serves_goals


def test_student_course_cap(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph, rules=[RuleSpec(kind=RuleKind.max_courses_per_term, value=3)])
    assert all(len(t.courses) <= 3 for t in p.terms)


def test_keep_pins_an_item(session: Session, graph: GraphStore) -> None:
    p = plan(session, graph, keep=[KeepItem(term=4, course_code="CS202")])
    assert any(i.course_code == "CS202" and i.term == 4 for i in p.items)


def test_contradictory_rules_are_infeasible(session: Session, graph: GraphStore) -> None:
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], rules=[
        RuleSpec(kind=RuleKind.require_course, course_code="CS301"),
        RuleSpec(kind=RuleKind.avoid_course, course_code="CS301"),
    ])
    assert not isinstance(solve(build_problem(session, graph, req)), PlanContent)
