"""Solve a Problem deterministically and turn the result into a PlanContent."""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model

from app.config import get_settings
from app.domain import GoalCoverage, MilestoneReason, MilestoneStatus, PlanContent, PlanItem, TermSummary
from app.llm.schemas import RuleKind
from app.planner.model import Built, Group, all_groups, build, milestone_reachable
from app.planner.problem import MilestoneInst, Problem, offering_study_slot
from app.study_calendar import missed_deadline_reason


@dataclass
class Unsolved:
    """No plan: either proven infeasible (with an unminimised core) or out of time."""

    status: str
    core: list[str]
    groups: list[Group]


def make_solver(time_limit: float | None = None) -> cp_model.CpSolver:
    solver = cp_model.CpSolver()
    prm = solver.parameters
    prm.num_workers = 1
    prm.random_seed = 0
    prm.max_deterministic_time = time_limit if time_limit is not None else get_settings().solver_time_limit
    prm.log_search_progress = False
    return solver


def solve(p: Problem) -> PlanContent | Unsolved:
    groups = all_groups(p)
    result = _solve_groups(p, groups)
    if p.study_days is None or not isinstance(result, Unsolved) or result.status != "INFEASIBLE":
        return result

    # Preserve every non-milestone requirement. Admit milestones by ID and skip
    # one only after proving it cannot coexist with requirements already admitted.
    required = [g for g in groups if g.kind != "milestone"]
    candidates = [g for g in groups if g.kind == "milestone"]
    if not candidates:
        return result
    baseline = _solve_groups(p, required)
    if isinstance(baseline, Unsolved):
        return baseline
    for g in candidates:
        trial = [*required, g]
        solver = make_solver()
        status = solver.Solve(build(p, trial, objective=False).model)
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            required.append(g)
        elif status != cp_model.INFEASIBLE:
            return Unsolved(solver.StatusName(status), [], trial)
    return _solve_groups(p, required)


def _solve_groups(p: Problem, groups: list[Group]) -> PlanContent | Unsolved:
    b = build(p, groups)
    solver = make_solver()
    status = solver.Solve(b.model)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return extract(b, solver, solver.StatusName(status))
    core: list[str] = []
    if status == cp_model.INFEASIBLE:
        by_index = {lit.Index(): name for name, lit in b.lits.items()}
        core = sorted(by_index[i] for i in solver.SufficientAssumptionsForInfeasibility() if i in by_index)
    return Unsolved(solver.StatusName(status), core, groups)


def is_feasible(p: Problem, groups: list[Group], time_limit: float = 5.0) -> bool:
    b = build(p, groups, objective=False)
    return make_solver(time_limit).Solve(b.model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)


def extract(b: Built, solver: cp_model.CpSolver, status: str) -> PlanContent:
    p = b.p
    chosen = sorted((k for k, v in b.x.items() if solver.Value(v)), key=lambda k: (k[1], k[0]))
    kept = {(k.course_code, k.term) for k in p.keep}
    gaps = {g: p.gap(g) for g in p.goal_skills}
    all_gap = set().union(*gaps.values()) if gaps else set()
    items = []
    for code, term in chosen:
        c = p.courses[code]
        covers = sorted(c.skills & all_gap)
        role = p.role[code]
        items.append(PlanItem(
            term=term, course_code=code, title=c.title, credits=c.credits, weekly_hours=c.hours, format=c.format,
            timeslot=p.pairs[(code, term)], covers=covers,
            serves_goals=sorted(g for g, gap in gaps.items() if c.skills & gap),
            reason="kept" if (code, term) in kept else role, frozen=(code, term) in kept,
            study_day=p.study_days[(code, term)] if p.study_days is not None else None,
        ))
    terms = []
    for t in p.terms:
        mine = [i for i in items if i.term == t]
        terms.append(TermSummary(term=t, name=p.term_names[t], credits=sum(i.credits for i in mine),
                                 weekly_hours=sum(i.weekly_hours for i in mine),
                                 courses=[i.course_code for i in mine]))
    planned_skills = set().union(*(p.courses[i.course_code].skills for i in items)) if items else set()
    coverage = [
        GoalCoverage(
            goal_id=g,
            required=sorted(p.goal_skills[g]),
            already_mastered=sorted(set(p.goal_skills[g]) & p.mastered),
            covered_by_plan=sorted(gap & planned_skills),
            not_covered={s: why_not_covered(p, s) for s in sorted(gap - planned_skills)},
        )
        for g, gap in sorted(gaps.items())
    ]
    return PlanContent(
        student_id=p.student_id, goal_ids=sorted(p.goal_skills), start_term=p.start, end_term=p.end,
        items=items, terms=terms, coverage=coverage, milestones=milestone_status(p, items),
        objective=int(solver.ObjectiveValue()), solver_status=status,
        blocked_windows=p.blocked_windows,
    )


def milestone_status(p: Problem, items: list[PlanItem]) -> list[MilestoneStatus]:
    out = []
    for m in p.milestones:
        deadline = p.start + m.within_terms - 1
        base = {"milestone_id": m.id, "goal_id": m.goal_id, "name": m.name, "skill_id": m.skill_id,
                "deadline_term": deadline}
        if p.study_days is not None:
            base["kind"] = m.kind
        if m.skill_id in p.mastered:
            out.append(MilestoneStatus(**base, status="already_mastered"))
            continue
        met = [i for i in items if i.term <= deadline and m.skill_id in p.courses[i.course_code].skills]
        if met:
            out.append(MilestoneStatus(**base, status="met", met_by=met[0].course_code))
        elif p.study_days is not None:
            reason, note = milestone_blocker(p, m, deadline)
            out.append(MilestoneStatus(**base, status="unreachable", reason_code=reason, note=note))
        else:
            note = why_not_covered(p, m.skill_id)
            if milestone_reachable(p, m.skill_id, deadline):
                note = "not met within the window"  # unreachable only when no eligible offering exists
            out.append(MilestoneStatus(**base, status="unreachable", note=note))
    return out


def milestone_blocker(p: Problem, m: MilestoneInst, deadline: int) -> tuple[MilestoneReason, str]:
    offerings = [pair for pair in p.pairs if m.skill_id in p.courses[pair[0]].skills]
    timely = [offering_study_slot(p, pair) for pair in offerings if pair[1] <= deadline]
    reason = missed_deadline_reason(timely, bool(offerings), p.blocked_windows)
    if reason == "no_eligible_offering":
        return reason, why_not_covered(p, m.skill_id)
    notes = {
        "insufficient_days": f"No eligible study day by term {deadline}",
        "constraint_conflict": "Cannot meet the deadline while preserving the other admitted requirements",
        "conflicts_with_exam_window": "Exam windows block all available study days by the deadline",
        "conflicts_with_booking": "Bookings block all available study days by the deadline",
        "conflicts_with_calendar": "Exam windows and bookings together block every timely study day",
    }
    return reason, notes[reason]


def why_not_covered(p: Problem, skill: str) -> str:
    teachers = sorted(c for c, info in p.courses.items() if skill in info.skills)
    if not teachers:
        return "no course in the catalogue teaches it"
    reasons = []
    for code in teachers:
        if code in p.pruned:
            reasons.append(f"{code}: {p.pruned[code]}")
            continue
        blockers = blocking_rules(p, code)
        reasons.append(f"{code}: {blockers}" if blockers else f"{code}: not chosen (rules, prerequisites or load)")
    return "; ".join(reasons)


def blocking_rules(p: Problem, code: str) -> str:
    """Rules that forbid every offering of this course in the window, if any do."""
    pairs = [(c, t) for c, t in p.pairs if c == code]
    for r in p.rules:
        s = r.spec
        if s.kind == RuleKind.avoid_course and s.course_code == code:
            return f"blocked by rule '{r.description}'"
        slots = [p.slots[sid] for k in pairs if (sid := p.pairs[k])]
        if not slots or len(slots) < len(pairs):
            continue
        if s.kind == RuleKind.no_class_before and all(sl.start < s.hour for sl in slots):
            return f"only offered at {slots[0].start}:00, blocked by rule '{r.description}'"
        if s.kind == RuleKind.no_class_after and all(sl.end > s.hour for sl in slots):
            return f"blocked by rule '{r.description}'"
        if s.kind == RuleKind.no_class_on_day and all(s.day in sl.days for sl in slots):
            return f"blocked by rule '{r.description}'"
    for pre, _ in p.prereqs.get(code, []):
        if p.satisfied(pre):
            continue
        if pre not in p.role:
            return f"needs {pre}, which can't be planned ({p.pruned.get(pre, 'not a candidate')})"
        if why := blocking_rules(p, pre):
            return f"needs {pre}, which is {why}"
    return ""
