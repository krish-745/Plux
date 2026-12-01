"""The levers as endpoints (T056): the planner's Python calls in app/planner/cases.py, behind HTTP.

POST /api/engine2/{sid}/levers/{kind}   {value, ...}  -> the change card and the plan diff, or 409 + blocked shape
GET  /api/engine2/{sid}/plan-or-blocked [?goal=G-ID]  -> the plan, "no plan yet" with a first step, or 409 + blocked

The blocked body is 04h section 2: {"error": "blocked", "detail": {blocked_by, rule_text, nearest}}. No model is
involved. The planner's database is a dependency (`planner_session`), so tests hand it a throwaway one. If the
prototype's database has no planner tables the routes answer 503 instead of creating them.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import Engine, create_engine, inspect, select
from sqlalchemy.orm import Session

from app.db import make_engine
from app.domain import PlanRequest
from app.graph.store import GraphStore
from app.models import Base, Plan, Student
from app.planner import cases
from app.planner.problem import build_problem
from app.planner.transcript import grades_of, study_plan
from prototype.api.config import get_p1_settings

router = APIRouter(prefix="/api/engine2", tags=["engine2"])

KINDS = ("study_time", "credits", "offering", "skill_score", "goal")


NOT_WIRED = "planner store not wired into the prototype yet"


@lru_cache(maxsize=2)
def _engine(url: str) -> Engine:
    if url.startswith("postgresql"):  # a database that is down must answer 503 fast, not hang the request
        return create_engine(url, future=True, connect_args={"connect_timeout": 3})
    return make_engine(url)


def planner_store_url() -> str:
    """The database the prototype runs on, as SQLAlchemy writes it (the psycopg 3 driver)."""
    url = get_p1_settings().database_url
    return url.replace("postgresql://", "postgresql+psycopg://", 1) if url.startswith("postgresql://") else url


def planner_session() -> Iterator[Session]:
    """A session on the prototype's own database, read-only in effect. If the planner's tables are not there,
    the answer is 503: this route never creates tables in a shared database."""
    engine = _engine(planner_store_url())
    try:
        present = set(inspect(engine).get_table_names())
    except Exception as exc:  # unreachable database, unknown driver
        raise HTTPException(503, NOT_WIRED) from exc
    if not set(Base.metadata.tables) <= present:
        raise HTTPException(503, NOT_WIRED)
    session = Session(engine, expire_on_commit=False)
    try:
        yield session
    finally:
        session.rollback()  # a lever never saves; the snapshot is the student's own
        session.close()


class LeverBody(BaseModel):
    """`value` is the main number or list: study_time the scale (0.5 is half), credits the remaining-credits
    limit, offering the new term, skill_score the score (0 to 1), goal the list of goal ids."""
    value: float | int | list[str] | None = None
    elective_slots: int | None = None  # credits
    course: str | None = None  # offering
    from_term: int | None = None  # offering
    skill: str | None = None  # skill_score
    source: str = "admin edit"  # skill_score: say "stronger evidence" for case 6
    goal: str | None = None  # the goal to plan for when the student has no stored plan yet


def _edit(kind: str, b: LeverBody) -> cases.Edit:
    def need(**fields: Any) -> None:
        missing = [k for k, v in fields.items() if v is None]
        if missing:
            raise HTTPException(422, f"{kind} needs {', '.join(missing)}")

    if kind == "study_time":
        need(value=b.value)
        return cases.StudyTime(scale=float(b.value))
    if kind == "credits":
        if b.value is None and b.elective_slots is None:
            raise HTTPException(422, "credits needs value (remaining credits) or elective_slots")
        return cases.Credits(remaining_credits=None if b.value is None else int(b.value),
                             elective_slots=b.elective_slots)
    if kind == "offering":
        need(course=b.course, from_term=b.from_term, value=b.value)
        return cases.OfferingTerm(course=b.course, from_term=b.from_term, to_term=int(b.value))
    if kind == "skill_score":
        need(skill=b.skill, value=b.value)
        return cases.SkillScore(skill=b.skill, score=float(b.value), source=b.source)
    need(value=b.value)
    goals = b.value if isinstance(b.value, list) else [str(b.value)]
    return cases.Goal(goal_ids=goals)


def _student(session: Session, sid: str) -> None:
    if session.get(Student, sid) is None:
        raise HTTPException(404, f"unknown student {sid}")


def _base_request(session: Session, sid: str, goal: str | None) -> PlanRequest | None:
    last = session.scalars(select(Plan).where(Plan.student_id == sid).order_by(Plan.version.desc())).first()
    if last is not None:
        return PlanRequest.model_validate(last.request)
    return PlanRequest(student_id=sid, goal_ids=[goal]) if goal else None


def _blocked(body: dict[str, Any]) -> JSONResponse:
    return JSONResponse(status_code=409, content=body)


@router.post("/{sid}/levers/{kind}")
def pull_lever(sid: str, kind: str, body: LeverBody, session: Session = Depends(planner_session)) -> Any:
    if kind not in KINDS:
        raise HTTPException(404, f"unknown lever {kind}; one of {', '.join(KINDS)}")
    _student(session, sid)
    edit = _edit(kind, body)
    req = _base_request(session, sid, body.goal)
    if req is None:
        say = cases.no_plan_yet(session, sid)
        return _blocked(cases.blocked_answer("no_plan", say["say"], say["first_step"]["say"]))
    res = cases.apply_edit(session, GraphStore.from_session(session), req, edit)
    if not res.ok:
        return _blocked(res.blocked)
    return {"ok": True, "kind": kind, "card": res.card, "changes": res.changes,
            "plan": res.plan.model_dump(mode="json"), "study": res.study.model_dump(mode="json")}


@router.get("/{sid}/plan-or-blocked")
def plan_or_blocked(sid: str, goal: str | None = None, session: Session = Depends(planner_session)) -> Any:
    _student(session, sid)
    req = _base_request(session, sid, goal)
    if req is None:
        return cases.no_plan_yet(session, sid)
    graph = GraphStore.from_session(session)
    plan, blocked = cases.plan_or_blocked(session, graph, req)
    if plan is None:
        return _blocked(blocked)
    study = study_plan(build_problem(session, graph, req), plan, grades_of(session, sid))
    return {"status": "plan", "plan": plan.model_dump(mode="json"), "study": study.model_dump(mode="json")}
