"""Adobe's eight cases as Python calls (T056): the levers, the blocked answer and the empty state.

Every call is deterministic and no model is involved (PRN-03). A lever applies its edit inside a savepoint
that is rolled back, so the snapshot the student started from is never changed by trying an edit; the same
snapshot and the same edit give the same plan. The answer is either a valid plan with a change card that
names the edit, or the `blocked` shape of 04h section 2. An invalid plan is never returned.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import Infeasibility, PlanContent, PlanRequest
from app.graph.store import GraphStore
from app.models import Evidence, Offering, Plan, Rule
from app.planner.conflicts import explain
from app.planner.levers import set_study_time
from app.planner.problem import build_problem
from app.planner.solve import solve
from app.planner.transcript import StudyPlan, grades_of, study_plan
from app.student_state import recompute_skill_state
from app.validator.check import validate_plan

# Rule-table kinds the credits lever reads. They are limits, not planning rules (problem.load_rules skips them).
MIN_CREDITS_ROW = "min_remaining_credits"
MIN_ELECTIVES_ROW = "min_elective_slots"
MINOR_MIN_CPI_ROW = "minor_cgpa"


# --- the edits ------------------------------------------------------------------------------------------


class StudyTime(BaseModel):  # case 1
    kind: Literal["study_time"] = "study_time"
    scale: float


class Credits(BaseModel):  # case 2
    kind: Literal["credits"] = "credits"
    remaining_credits: int | None = None
    elective_slots: int | None = None


class Minor(BaseModel):  # case 3
    kind: Literal["minor"] = "minor"
    name: str


class OfferingTerm(BaseModel):  # case 4
    kind: Literal["offering"] = "offering"
    course: str
    from_term: int
    to_term: int


class SkillScore(BaseModel):  # cases 5 and 6: a score for a skill (low, or stronger evidence)
    kind: Literal["skill_score"] = "skill_score"
    skill: str
    score: float
    source: str = "admin edit"


class Goal(BaseModel):  # case 7
    kind: Literal["goal"] = "goal"
    goal_ids: list[str]


Edit = StudyTime | Credits | Minor | OfferingTerm | SkillScore | Goal


class LeverResult(BaseModel):
    ok: bool
    card: str  # the change card: names the edit and what it did
    plan: PlanContent | None = None
    study: StudyPlan | None = None
    changes: dict[str, Any] = {}
    blocked: dict[str, Any] | None = None  # {"error": "blocked", "detail": {blocked_by, rule_text, nearest}}


# --- the blocked answer (case 8) -----------------------------------------------------------------------------


def blocked_answer(blocked_by: str, rule_text: str, nearest: str | None) -> dict[str, Any]:
    return {"error": "blocked", "detail": {"blocked_by": blocked_by, "rule_text": rule_text, "nearest": nearest}}


def blocked_from(inf: Infeasibility) -> dict[str, Any]:
    # Name a rule the student can act on before a core course or a prerequisite, which they cannot.
    first = next((c for c in inf.conflict if c.relaxable), inf.conflict[0] if inf.conflict else None)
    repair = next((r for r in inf.repairs if r.verified), None)
    return blocked_answer(
        first.group if first else f"solver:{inf.status}",
        first.detail if first else inf.summary,
        f"{repair.action} {repair.target}: {repair.detail}" if repair else None)


def plan_or_blocked(session: Session, graph: GraphStore, req: PlanRequest) -> tuple[PlanContent | None, dict | None]:
    """A valid plan, or the blocked shape. A plan the independent validator rejects is blocked, never returned."""
    p = build_problem(session, graph, req)
    result = solve(p)
    if not isinstance(result, PlanContent):
        return None, blocked_from(explain(session, graph, req, p, result))
    violations = validate_plan(session, req, result)
    if violations:
        v = violations[0]
        return None, blocked_answer(f"validator:{v.kind}", v.detail, None)
    return result, None


def no_plan_yet(session: Session, student_id: str, goal_ids: list[str] | None = None) -> dict[str, Any] | None:
    """The empty state: a student with no stored plan gets told so, with the first step."""
    if session.scalars(select(Plan).where(Plan.student_id == student_id)).first() is not None:
        return None
    step = ({"action": "build_plan", "goal_ids": goal_ids, "say": "Build your first plan for this goal."}
            if goal_ids else {"action": "choose_goal", "say": "Pick the goal you are aiming at; the plan starts there."}
            )
    return {"status": "no_plan_yet", "say": "You have no plan yet.", "first_step": step}


# --- the levers --------------------------------------------------------------------------------------------


@contextmanager
def scratch(session: Session) -> Iterator[None]:
    """Edits inside are rolled back on exit: trying a lever leaves the snapshot as it was."""
    session.flush()
    sp = session.begin_nested()
    try:
        yield
    finally:
        sp.rollback()


def _items(plan: PlanContent) -> dict[str, int]:
    return {i.course_code: i.term for i in plan.items}


def diff_text(old: PlanContent, new: PlanContent) -> tuple[dict[str, Any], str]:
    a, b = _items(old), _items(new)
    added = sorted(set(b) - set(a))
    dropped = sorted(set(a) - set(b))
    moved = sorted((c, a[c], b[c]) for c in set(a) & set(b) if a[c] != b[c])
    changes = {"added": added, "dropped": dropped, "moved": [{"course": c, "from": x, "to": y} for c, x, y in moved]}
    parts = []
    if added:
        parts.append("added " + ", ".join(f"{c} (term {b[c]})" for c in added))
    if dropped:
        parts.append("dropped " + ", ".join(dropped))
    if moved:
        parts.append("moved " + ", ".join(f"{c} term {x} to {y}" for c, x, y in moved))
    return changes, ("; ".join(parts) if parts else "no course changed")


def _institute_rule(session: Session, kind: str) -> Rule | None:
    return session.scalars(select(Rule).where(Rule.kind == kind, Rule.scope == "institute").order_by(Rule.id)).first()


def _blocked(card: str, blocked: dict) -> LeverResult:
    return LeverResult(ok=False, card=card, blocked=blocked)


def apply_edit(session: Session, graph: GraphStore, req: PlanRequest, edit: Edit) -> LeverResult:
    """Re-plan from the snapshot with one edit. The card names the edit; the plan is valid or the answer is blocked."""
    if isinstance(edit, Minor):
        row = _institute_rule(session, MINOR_MIN_CPI_ROW)
        minimum = row.params.get("value") if row is not None else None
        if minimum is None:
            reason = f"The '{MINOR_MIN_CPI_ROW}' rule for minor eligibility is not published (T033)."
        else:
            reason = f"The rule table sets minimum CPI at {minimum}. Minor course requirements are not published (T033)."
        return _blocked(f"Edit: minor {edit.name}.", blocked_answer(MINOR_MIN_CPI_ROW, reason, None))

    limits = []
    if isinstance(edit, Credits):
        limits = _credit_limits(session, edit)
        if isinstance(limits, LeverResult):
            return limits

    base, blocked = plan_or_blocked(session, graph, req)
    if base is None:
        return _blocked("The plan before the edit was already blocked.", blocked)
    base_study = study_plan(build_problem(session, graph, req), base, grades_of(session, req.student_id))

    if isinstance(edit, StudyTime):
        words = f"study time x{edit.scale:g}"
        study = set_study_time(base_study, edit.scale, edit=words)
        return LeverResult(ok=True, card=f"Edit: {words}. Courses unchanged, core kept. {study.reason}", plan=base,
                           study=study, changes={"added": [], "dropped": [], "moved": []})

    new_req = req
    with scratch(session):
        if isinstance(edit, Credits):
            res = _credits(session, graph, req, edit, base, limits)
            if isinstance(res, LeverResult):
                return res
            plan, words = res
        else:
            if isinstance(edit, OfferingTerm):
                row = session.get(Offering, (edit.course, edit.from_term))
                if row is None:
                    return _blocked(f"Edit: move {edit.course} from term {edit.from_term}.",
                                    blocked_answer(f"offering:{edit.course}", f"{edit.course} is not offered in term "
                                                   f"{edit.from_term}", None))
                if session.get(Offering, (edit.course, edit.to_term)) is None:
                    session.add(Offering(course_code=edit.course, term=edit.to_term, timeslot_id=row.timeslot_id))
                session.delete(row)
                words = f"{edit.course} offered in term {edit.to_term} instead of term {edit.from_term}"
            elif isinstance(edit, SkillScore):
                session.add(Evidence(student_id=req.student_id, kind="quiz", skill_id=edit.skill, score=edit.score,
                                     source=edit.source))
                recompute_skill_state(session, req.student_id)
                words = f"score {edit.score:g} for skill {edit.skill}"
            else:
                new_req = req.model_copy(update={"goal_ids": edit.goal_ids})
                words = f"goal changed from {', '.join(req.goal_ids)} to {', '.join(edit.goal_ids)}"
            session.flush()
            plan, blocked = plan_or_blocked(session, graph, new_req)
            if plan is None:
                return _blocked(f"Edit: {words}.", blocked)
        study = study_plan(build_problem(session, graph, new_req), plan, grades_of(session, req.student_id))
    changes, text = diff_text(base, plan)
    return LeverResult(ok=True, card=f"Edit: {words}. Plan: {text}.", plan=plan, study=study, changes=changes)


def _credit_limits(session: Session, edit: Credits) -> LeverResult | list[tuple[str, int, str, Rule]]:
    asked = (("remaining credits", edit.remaining_credits, MIN_CREDITS_ROW),
             ("elective slots", edit.elective_slots, MIN_ELECTIVES_ROW))
    limits = []
    for label, value, row_kind in asked:
        if value is None:
            continue
        row = _institute_rule(session, row_kind)
        if row is None:
            return _blocked(f"Edit: {label} to {value}.", blocked_answer(
                row_kind, f"The '{row_kind}' rule for {label} is not published (T033).", None))
        limits.append((label, value, row_kind, row))
    return limits


def _credits(session: Session, graph: GraphStore, req: PlanRequest, edit: Credits,
             base: PlanContent, limits: list[tuple[str, int, str, Rule]]) -> LeverResult | tuple[PlanContent, str]:
    words = []
    for label, value, row_kind, row in limits:
        limit = int(row.params["value"])
        if value < limit:
            return _blocked(f"Edit: {label} to {value}.", blocked_answer(
                row_kind, f"At least {limit} {label} are required (rule table).", f"{label} {limit}"))
        words.append(f"{label} limited to {value}")
    p = build_problem(session, graph, req)
    p.credit_budget, p.elective_budget = edit.remaining_credits, edit.elective_slots
    result = solve(p)
    if not isinstance(result, PlanContent):
        return _blocked("Edit: " + ", ".join(words) + ".", blocked_from(explain(session, graph, req, p, result)))
    violations = validate_plan(session, req, result)
    if violations:
        return _blocked("Edit: " + ", ".join(words) + ".", blocked_answer(
            f"validator:{violations[0].kind}", violations[0].detail, None))
    cost = _cost(base, result)
    return result, ", ".join(words) + (f". Cost: {cost}" if cost else "")


def _cost(old: PlanContent, new: PlanContent) -> str:
    def covered(plan: PlanContent) -> set[str]:
        return {s for g in plan.coverage for s in g.covered_by_plan}

    lost = sorted(covered(old) - covered(new))
    credits = sum(i.credits for i in old.items) - sum(i.credits for i in new.items)
    bits = [f"{credits} fewer credits"] if credits else []
    if lost:
        bits.append("no longer covered: " + ", ".join(lost))
    return "; ".join(bits)
