from ortools.sat.python import cp_model

from app.domain import PlanRequest
from app.planner import conflicts
from app.planner.model import all_groups
from app.planner.problem import build_problem
from app.planner.solve import Unsolved, is_feasible


REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])


def test_feasibility_returns_none_for_unknown(session, graph, monkeypatch):
    problem = build_problem(session, graph, REQ)
    monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
    assert is_feasible(problem, all_groups(problem)) is None


def test_unknown_conflict_probe_does_not_invent_a_conflict(session, graph, monkeypatch):
    problem = build_problem(session, graph, REQ)
    groups = all_groups(problem)
    monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
    result = conflicts.explain(session, graph, REQ, problem, Unsolved("INFEASIBLE", [], groups))
    assert result.status == "INFEASIBLE"  # the main solve proved it, only its explanation timed out
    assert result.conflict == result.repairs == []
    assert "timed out" in result.summary


def test_quickxplain_propagates_unknown_inside_recursion():
    from app.planner.model import Group

    a, b = [Group(name=n, kind="rule", detail=n, relaxable=False, data={}, add=lambda *_: None)
            for n in ("a", "b")]

    def consistent(groups):
        return False if len(groups) == 2 else None

    assert conflicts.quickxplain([a, b], consistent) is None
