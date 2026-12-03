"""Plan lifecycle: plan -> validate -> store, and rolling-horizon re-planning.

Every plan leaves through `create_plan` or `replan`, and both refuse to store or return a plan the
independent validator rejects.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import Infeasibility, KeepItem, PlanContent, PlanItem, PlanRequest, Violation, canonical_json
from app.graph.store import GraphStore
from app.llm.schemas import RuleSpec
from app.models import Course, Evidence, Plan, Skill, Student
from app.models import PlanItem as PlanItemRow
from app.planner.conflicts import plan_or_explain
from app.student_state import PASS, recompute_skill_state
from app.validator.check import validate_plan


class PlanRejected(Exception):
    """The planner produced a plan the validator refused. Never shown to anyone."""

    def __init__(self, violations: list[Violation]) -> None:
        super().__init__(f"{len(violations)} violation(s): " + "; ".join(v.detail for v in violations[:5]))
        self.violations = violations


class EvidenceIn(BaseModel):
    kind: str = Field(pattern="^(claim|quiz|grade|course_completed)$")
    skill_id: str | None = None
    course_code: str | None = None
    term: int | None = None
    score: float = Field(ge=0, le=1)
    source: str = "replan"


class ReplanRequest(BaseModel):
    evidence: list[EvidenceIn] = Field(default_factory=list)
    current_term: int | None = None  # advance the clock; earlier terms freeze
    rules: list[RuleSpec] | None = None  # replaces the request's student rules when given
    keep: list[KeepItem] | None = None


class StoredPlan(BaseModel):
    id: int
    student_id: str
    version: int
    parent_id: int | None
    status: str  # feasible | infeasible
    request: PlanRequest
    plan: PlanContent | None
    infeasibility: Infeasibility | None
    frozen_items: list[PlanItem]
    validator: dict[str, Any]
    diff: dict[str, Any] | None
    content_hash: str


# --- create --------------------------------------------------------------------------------------


def create_plan(session: Session, graph: GraphStore, req: PlanRequest, *, parent: Plan | None = None,
                frozen: list[PlanItem] | None = None) -> StoredPlan:
    result = plan_or_explain(session, graph, req)
    validator: dict[str, Any] = {"checked": False, "ok": None, "violations": []}
    if isinstance(result, PlanContent):
        violations = validate_plan(session, req, result)
        if violations:
            raise PlanRejected(violations)
        validator = {"checked": True, "ok": True, "violations": []}
    diff = plan_diff(parent, result) if parent is not None else None
    row = Plan(
        student_id=req.student_id,
        version=(parent.version + 1) if parent else 1,
        parent_id=parent.id if parent else None,
        status="feasible" if isinstance(result, PlanContent) else "infeasible",
        request=req.model_dump(mode="json"),
        content=result.model_dump(mode="json"),
        content_hash=_hash(result),
        validator=validator,
        diff=diff,
    )
    session.add(row)
    session.flush()
    for it in frozen or []:
        session.add(_item_row(row.id, it, frozen=True))
    if isinstance(result, PlanContent):
        for it in result.items:
            session.add(_item_row(row.id, it, frozen=False))
    session.flush()
    return load_plan(session, row.id)


def _hash(result: PlanContent | Infeasibility) -> str:
    import hashlib

    return hashlib.sha256(canonical_json(result.model_dump(mode="json")).encode()).hexdigest()


def _item_row(plan_id: int, it: PlanItem, *, frozen: bool) -> PlanItemRow:
    return PlanItemRow(plan_id=plan_id, term=it.term, course_code=it.course_code, frozen=frozen,
                       covers=it.covers, serves_goals=it.serves_goals, reason=it.reason)


def load_plan(session: Session, plan_id: int) -> StoredPlan:
    row = session.get(Plan, plan_id)
    if row is None:
        raise KeyError(f"plan {plan_id}")
    feasible = row.status == "feasible"
    frozen_rows = session.scalars(select(PlanItemRow).where(PlanItemRow.plan_id == plan_id,
                                                            PlanItemRow.frozen.is_(True))
                                  .order_by(PlanItemRow.term, PlanItemRow.course_code))
    return StoredPlan(
        id=row.id, student_id=row.student_id, version=row.version, parent_id=row.parent_id, status=row.status,
        request=PlanRequest.model_validate(row.request),
        plan=PlanContent.model_validate(row.content) if feasible else None,
        infeasibility=None if feasible else Infeasibility.model_validate(row.content),
        frozen_items=[_frozen_item(session, r) for r in frozen_rows],
        validator=row.validator, diff=row.diff, content_hash=row.content_hash,
    )


def _frozen_item(session: Session, r: PlanItemRow) -> PlanItem:
    c = session.get(Course, r.course_code)
    return PlanItem(term=r.term, course_code=r.course_code, title=c.title, credits=c.credits,
                    weekly_hours=c.weekly_hours, format=c.format, timeslot=None, covers=r.covers,
                    serves_goals=r.serves_goals, reason=r.reason, frozen=True)


# --- re-plan -------------------------------------------------------------------------------------


def replan(session: Session, graph: GraphStore, plan_id: int, change: ReplanRequest) -> StoredPlan:
    """Rolling horizon: record evidence, freeze terms before the current one, re-solve the rest."""
    prev = session.get(Plan, plan_id)
    if prev is None:
        raise KeyError(f"plan {plan_id}")
    old = load_plan(session, plan_id)
    student = session.get(Student, prev.student_id)
    _record_evidence(session, graph, student.id, change.evidence)
    if change.current_term is not None:
        if change.current_term < student.current_term:
            raise ValueError("current_term can't move backwards")
        student.current_term = change.current_term
    recompute_skill_state(session, student.id)
    session.flush()

    now = student.current_term
    old_items = old.plan.items if old.plan else []
    graded = _graded(session, student.id)
    newly_frozen = [
        it.model_copy(update={"frozen": True,
                              "reason": "failed" if graded.get(it.course_code, 1.0) < PASS else "taken"})
        for it in old_items if it.term < now
    ]
    frozen = sorted([*old.frozen_items, *newly_frozen], key=lambda i: (i.term, i.course_code))
    assume = sorted({*old.request.assume_passed,
                     *(it.course_code for it in newly_frozen if it.course_code not in graded)})

    end = (old.plan.end_term if old.plan else old.request.horizon_terms + (old.request.start_term or now) - 1)
    req = old.request.model_copy(update={
        "start_term": now,
        "horizon_terms": max(1, end - now + 1),
        "rules": change.rules if change.rules is not None else old.request.rules,
        "keep": [k for k in (change.keep if change.keep is not None else old.request.keep) if k.term >= now],
        "assume_passed": assume,
    })
    return create_plan(session, graph, req, parent=prev, frozen=frozen)


def _record_evidence(session: Session, graph: GraphStore, student_id: str, evidence: list[EvidenceIn]) -> None:
    codes, skills = set(graph.course_codes()), {s for s in session.scalars(select(Skill.id))}
    for e in evidence:
        if e.course_code is not None and e.course_code not in codes:
            raise KeyError(f"unknown course {e.course_code}")
        if e.skill_id is not None and e.skill_id not in skills:
            raise KeyError(f"unknown skill {e.skill_id}")
        if e.kind in ("course_completed", "grade") and not e.course_code:
            raise ValueError(f"{e.kind} evidence needs a course_code")
        if e.kind in ("quiz", "claim") and not e.skill_id:
            raise ValueError(f"{e.kind} evidence needs a skill_id")
        session.add(Evidence(student_id=student_id, **e.model_dump()))
    session.flush()


def _graded(session: Session, student_id: str) -> dict[str, float]:
    """Course -> best completion score on record (pass or fail)."""
    out: dict[str, float] = {}
    for e in session.scalars(select(Evidence).where(Evidence.student_id == student_id,
                                                    Evidence.kind.in_(["course_completed", "grade"]))):
        if e.course_code:
            out[e.course_code] = max(out.get(e.course_code, 0.0), e.score)
    return out


def plan_diff(parent: Plan, new: PlanContent | Infeasibility) -> dict[str, Any]:
    """Compare the parent's items from the new start term onwards with the new plan."""
    old_items: list[dict[str, Any]] = parent.content.get("items", []) if parent.status == "feasible" else []
    start = new.start_term if isinstance(new, PlanContent) else 0
    before = {i["course_code"]: i["term"] for i in old_items if i["term"] >= start}
    after = {i.course_code: i.term for i in new.items} if isinstance(new, PlanContent) else {}
    old_cov = {s for i in old_items if i["term"] >= start for s in i["covers"]}
    new_cov = {s for i in new.items for s in i.covers} if isinstance(new, PlanContent) else set()
    return {
        "from_version": parent.version,
        "from_status": parent.status,
        "added": sorted([{"course_code": c, "term": t} for c, t in after.items() if c not in before],
                        key=lambda d: (d["term"], d["course_code"])),
        "removed": sorted([{"course_code": c, "term": t} for c, t in before.items() if c not in after],
                          key=lambda d: (d["term"], d["course_code"])),
        "moved": sorted([{"course_code": c, "from_term": before[c], "to_term": t}
                         for c, t in after.items() if c in before and before[c] != t],
                        key=lambda d: (d["course_code"],)),
        "unchanged": sorted(c for c, t in after.items() if before.get(c) == t),
        "skills_gained": sorted(new_cov - old_cov),
        "skills_lost": sorted(old_cov - new_cov),
    }

