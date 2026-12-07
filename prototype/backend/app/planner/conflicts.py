"""Infeasibility explanation: a minimal conflicting set of constraint groups (QuickXPlain over CP-SAT
feasibility checks), plus repairs that are each verified by re-solving.

The output is structured data. Words for the student come from a template here, or from the LLM
layer (Phase 8), which may only rephrase this data.
"""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.domain import ConflictItem, Infeasibility, PlanContent, PlanRequest, Repair
from app.graph.store import GraphStore
from app.planner.model import Group, all_groups
from app.planner.problem import Problem, build_problem
from app.planner.solve import Unsolved, is_feasible, solve

_KINDS = ["core", "prereq", "rule", "hours_cap", "milestone", "keep", "headroom", "budget"]
KIND_ORDER = {k: i for i, k in enumerate(_KINDS)}


def quickxplain(groups: list[Group], consistent: Callable[[list[Group]], bool | None]) -> list[Group] | None:
    """Junker's QuickXPlain. `groups` is ordered most-preferred first; returns a minimal conflict.
    Assumes consistent([]) and not consistent(groups)."""

    def qx(background: list[Group], delta: list[Group], cands: list[Group]) -> list[Group] | None:
        if delta:
            status = consistent(background)
            if status is None:
                return None
            if status is False:
                return []
        if len(cands) == 1:
            return cands
        k = len(cands) // 2
        c1, c2 = cands[:k], cands[k:]
        d2 = qx(background + c1, c1, c2)
        if d2 is None:
            return None
        d1 = qx(background + d2, d2, c1)
        return None if d1 is None else d1 + d2

    if not groups:
        return []
    status = consistent(groups)
    return qx([], [], groups) if status is False else ([] if status else None)


def _order(groups: list[Group]) -> list[Group]:
    return sorted(groups, key=lambda g: (KIND_ORDER.get(g.kind, 9), g.name))


def minimal_conflict(p: Problem, unsolved: Unsolved) -> list[Group] | None:
    by_name = {g.name: g for g in unsolved.groups}

    def consistent(subset: list[Group]) -> bool | None:
        return is_feasible(p, subset)

    structural = consistent([])
    if structural is not True:
        return None if structural is None else []
    seed = [by_name[n] for n in unsolved.core if n in by_name]
    conflict = quickxplain(_order(seed), consistent)
    if conflict == []:  # an empty or satisfiable core: fall back to every group
        conflict = quickxplain(_order(unsolved.groups), consistent)
    return None if conflict is None else _order(conflict)


def _conflict_item(g: Group) -> ConflictItem:
    return ConflictItem(group=g.name, kind=g.kind, detail=g.detail, relaxable=g.relaxable, data=g.data)


def repairs_for(p: Problem, conflict: list[Group], groups: list[Group],
                widen: Callable[[], Problem | None]) -> list[Repair]:
    out = []
    for g in conflict:
        rest = [x for x in groups if x.name != g.name]
        action = "relax" if g.relaxable else "request_exception"
        verb = "Drop" if g.relaxable else "Ask the academic office for an exception to"
        out.append(Repair(action=action, target=g.name, detail=f"{verb}: {g.detail}",
                          verified=is_feasible(p, rest) is True))
    wider = widen()
    if wider is not None:
        ok = isinstance(solve(wider), PlanContent)
        out.append(Repair(action="extend_horizon", target="horizon",
                          detail=f"Plan over {len(wider.terms)} terms instead of {len(p.terms)}", verified=ok))
    return out


def summarise(conflict: list[ConflictItem], repairs: list[Repair]) -> str:
    if not conflict:
        return "No plan was found in the time allowed. Try a shorter horizon or fewer rules."
    lines = ["These requirements can't all hold at once:"]
    lines += [f"- {c.detail}" for c in conflict]
    working = [r for r in repairs if r.verified]
    if working:
        lines.append("Any one of these would make a plan possible:")
        lines += [f"- {r.detail}" for r in working]
    else:
        lines.append("No single repair was verified.")
    return "\n".join(lines)


def plan_or_explain(session: Session, graph: GraphStore, req: PlanRequest) -> PlanContent | Infeasibility:
    """The deterministic pipeline: prune, solve, and on failure explain."""
    p = build_problem(session, graph, req)
    result = solve(p)
    if isinstance(result, PlanContent):
        return result
    return explain(session, graph, req, p, result)


def explain(session: Session, graph: GraphStore, req: PlanRequest, p: Problem, unsolved: Unsolved) -> Infeasibility:
    if unsolved.status != "INFEASIBLE":
        return Infeasibility(student_id=p.student_id, goal_ids=sorted(req.goal_ids), status=unsolved.status,
                             conflict=[], repairs=[], summary=summarise([], []))
    conflict = minimal_conflict(p, unsolved)
    if conflict is None:
        return Infeasibility(student_id=p.student_id, goal_ids=sorted(req.goal_ids), status=unsolved.status,
                             conflict=[], repairs=[], summary="No plan meets these requirements. "
                             "The search for the conflicting rules timed out.")

    def widen() -> Problem | None:
        if p.end >= 8 or req.horizon_terms >= 8:
            return None
        return build_problem(session, graph, req.model_copy(update={"horizon_terms": req.horizon_terms + 1}))

    repairs = repairs_for(p, conflict, all_groups(p), widen)
    items = [_conflict_item(g) for g in conflict]
    summary = summarise(items, repairs) if items else "No plan satisfies the fixed planning constraints."
    return Infeasibility(student_id=p.student_id, goal_ids=sorted(req.goal_ids), status="INFEASIBLE",
                         conflict=items, repairs=repairs, summary=summary)
