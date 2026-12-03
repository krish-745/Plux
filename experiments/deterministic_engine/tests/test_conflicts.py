from __future__ import annotations

from sqlalchemy.orm import Session

from app.domain import Infeasibility, KeepItem, PlanContent, PlanRequest
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.planner.conflicts import plan_or_explain, quickxplain
from app.planner.model import all_groups
from app.planner.problem import build_problem
from app.planner.solve import is_feasible


def explain(session: Session, graph: GraphStore, **kw: object) -> Infeasibility:
    req = PlanRequest(**({"student_id": "stu-a", "goal_ids": ["G-SDE"], "horizon_terms": 4} | kw))
    out = plan_or_explain(session, graph, req)
    assert isinstance(out, Infeasibility), "expected no plan"
    return out


def names(out: Infeasibility) -> set[str]:
    return {c.group for c in out.conflict}


def test_quickxplain_on_toy_sets() -> None:
    class G:  # minimal stand-in for Group
        def __init__(self, n: str) -> None:
            self.name = n

    gs = [G(n) for n in "abcdef"]
    # inconsistent iff it contains both b and e
    def ok(sub: list) -> bool:
        return not {"b", "e"} <= {g.name for g in sub}
    assert sorted(g.name for g in quickxplain(gs, ok)) == ["b", "e"]
    assert quickxplain(gs, lambda s: True) == []


def test_require_and_avoid(session: Session, graph: GraphStore) -> None:
    out = explain(session, graph, rules=[RuleSpec(kind=RuleKind.require_course, course_code="CS301"),
                                         RuleSpec(kind=RuleKind.avoid_course, course_code="CS301")])
    assert names(out) == {"rule:req:avoid_course:course_code=CS301", "rule:req:require_course:course_code=CS301"}
    assert all(r.verified for r in out.repairs if r.action == "relax")
    assert "CS301" in out.summary


def test_8am_rule_against_required_8am_course(session: Session, graph: GraphStore) -> None:
    out = explain(session, graph, rules=[RuleSpec(kind=RuleKind.no_class_before, hour=9),
                                         RuleSpec(kind=RuleKind.require_course, course_code="CS204")])
    assert names(out) == {"rule:req:no_class_before:hour=9", "rule:req:require_course:course_code=CS204"}


def test_student_cap_against_institute_minimum(session: Session, graph: GraphStore) -> None:
    out = explain(session, graph, rules=[RuleSpec(kind=RuleKind.max_courses_per_term, value=1)])
    assert "rule:R-MINCR" in names(out)
    by_target = {r.target: r for r in out.repairs}
    assert by_target["rule:R-MINCR"].action == "request_exception"
    assert by_target["rule:req:max_courses_per_term:value=1"].action == "relax"
    assert by_target["rule:req:max_courses_per_term:value=1"].verified


def test_horizon_repair(session: Session, graph: GraphStore) -> None:
    # CS203 is only offered in even terms; a one-term plan from term 3 can't include it.
    out = explain(session, graph, horizon_terms=1, rules=[RuleSpec(kind=RuleKind.require_course,
                                                                   course_code="CS203")])
    assert "rule:req:require_course:course_code=CS203" in names(out)
    widen = [r for r in out.repairs if r.action == "extend_horizon"]
    assert widen and widen[0].verified


def test_keep_in_wrong_term(session: Session, graph: GraphStore) -> None:
    out = explain(session, graph, keep=[KeepItem(term=3, course_code="CS203")])
    assert names(out) == {"keep:3:CS203"}


def test_conflicts_are_minimal(session: Session, graph: GraphStore) -> None:
    cases = [
        {"rules": [RuleSpec(kind=RuleKind.max_courses_per_term, value=1)]},
        {"rules": [RuleSpec(kind=RuleKind.no_class_before, hour=9),
                   RuleSpec(kind=RuleKind.require_course, course_code="CS204")]},
        {"rules": [RuleSpec(kind=RuleKind.max_weekly_hours, value=5)]},
    ]
    for kw in cases:
        req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], **kw)
        out = plan_or_explain(session, graph, req)
        assert isinstance(out, Infeasibility)
        p = build_problem(session, graph, req)
        groups = {g.name: g for g in all_groups(p)}
        conflict = [groups[c.group] for c in out.conflict]
        assert not is_feasible(p, conflict)
        for drop in conflict:
            assert is_feasible(p, [g for g in conflict if g is not drop]), drop.name


def test_explanation_is_deterministic(session: Session, graph: GraphStore) -> None:
    kw = {"rules": [RuleSpec(kind=RuleKind.max_courses_per_term, value=1)]}
    assert explain(session, graph, **kw).canonical() == explain(session, graph, **kw).canonical()


def test_feasible_request_still_plans(session: Session, graph: GraphStore) -> None:
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])
    assert isinstance(plan_or_explain(session, graph, req), PlanContent)
