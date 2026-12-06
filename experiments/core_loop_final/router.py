"""HTTP surface, ready to mount on the unified backend: `app.include_router(router)` (prefix /api/core-loop).
Each request opens one connection (DATABASE_URL, as the rest of the base) and one CoreLoop, so it sees the versions
active at that moment. Every request also pokes scheduler.py, which runs the nightly batch
once a night after 03:00 (see nightly.run_if_due). The nightly job is also exposed for the admin lab, and jobs.py
lets the base's job worker run it.
"""

from __future__ import annotations

import hashlib
from contextlib import contextmanager
from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ValidationError

from . import nightly, scheduler
from .catalogue import PgCatalogue, prerequisites
from .core import AnswerEvent, Item
from .engine import CoreLoop
from .resources import EXPERT_SKIP, LAPSE, LOCKED, NONE, ON_REQUEST, PRIMER, SCAFFOLD, STUCK, ResourceEvent
from .store import PgStore, connect

router = APIRouter(prefix="/api/core-loop", tags=["core-loop"])


def _loop(conn) -> CoreLoop:
    scheduler.poke()  # starts tonight's nightly batch in the background if it is due (never blocks)
    return CoreLoop(PgStore(conn), catalogue=PgCatalogue(conn), prereq_fn=lambda s: prerequisites(conn, s))


class ItemIn(BaseModel):
    id: str
    skill_id: str
    family: str
    format: str
    n_options: int | None = None
    difficulty: float | None = Field(None, ge=1, le=10)
    split: str = Field("practice", pattern="^(practice|holdout)$")
    expected_ms: float | None = None


class AnswerIn(BaseModel):
    event_id: str
    skill_id: str
    item_id: str
    at: datetime | None = None
    mode: str = Field(..., pattern="^(practice|review|confirm|review_confirm)$")
    first_correct: bool | None
    final_correct: bool | None
    attempts: int = 1
    hints_before_first: int = 0
    hint_kinds: list[str] = []
    revealed: bool = False
    active_ms: int | None = None
    answer_changed: bool = False
    timed: bool = False  # inside a timed, mock or mixed set
    resources_before: int | None = None  # None: the engine counts lessons opened since the last answer


class WeeklyPlanIn(BaseModel):
    event_id: str
    event: dict = Field(default_factory=dict)
    week_options: dict | None = None
    spent_minutes: int | None = None
    today_spent_minutes: int | None = None
    session_history: list[dict] | None = None
    preset_override: str | None = None
    planning_options: dict | None = None


class WeeklyAnswerIn(WeeklyPlanIn):
    answer: AnswerIn


class ResourceEventIn(BaseModel):
    learner_id: str
    skill_id: str
    resource_id: str
    trigger: str
    action: str = Field(..., pattern="^(opened|completed|dismissed)$")
    at: datetime | None = None
    event_id: str | None = None


class ExamIn(BaseModel):
    id: str = Field(min_length=1)
    course_id: str = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime


class ExamTimetableIn(BaseModel):
    exams: list[ExamIn] = Field(min_length=1)
    target_grade: Literal["A", "B", "C"] | None = None


class RevisionPlanIn(BaseModel):
    target_grade: Literal["A", "B", "C"] | None = None
    available_minutes_by_date: dict[date, Annotated[int, Field(ge=0)]] | None = None
    at: datetime | None = None


_TRIGGERS = (LOCKED, EXPERT_SKIP, LAPSE, STUCK, SCAFFOLD, PRIMER, NONE, ON_REQUEST)


def _now(at: datetime | None) -> datetime:
    at = at or datetime.now(UTC)
    return at if at.tzinfo else at.replace(tzinfo=UTC)


@contextmanager
def _kg():
    """The knowledge graph on its own connection: KG reads tuple rows, the core loop's store reads dict rows."""
    import psycopg
    from psycopg.rows import tuple_row

    from experiments.core_loop_final.planner.store import KG

    from .store import database_url

    with psycopg.connect(database_url(), row_factory=tuple_row) as kg_conn:
        yield KG(kg_conn)


def _local(at: datetime) -> datetime:
    """A time in the academic calendar's timezone; a naive time is taken to be local already."""
    from experiments.core_loop_final.planner.calendar_plan import TIMEZONE
    return at.replace(tzinfo=TIMEZONE) if at.tzinfo is None else at.astimezone(TIMEZONE)


@router.post("/items")
def register_items(items: list[ItemIn]):
    with connect() as conn:
        n = _loop(conn).register_items([Item(**i.model_dump()) for i in items])
        conn.commit()
        return {"registered": len(items), "new": n}


@router.get("/{learner_id}/next")
def next_question(learner_id: str, skill_id: str):
    with connect() as conn:
        loop = _loop(conn)
        now = _now(None)
        d = loop.next_question(learner_id, skill_id, now)
        out = {**d.__dict__, "resources": loop.recommend(learner_id, skill_id, now)}
        conn.commit()
        return out


@router.post("/{learner_id}/answer")
def record_answer(learner_id: str, body: AnswerIn):
    e = AnswerEvent(learner_id=learner_id, **{**body.model_dump(), "at": _now(body.at),
                                              "hint_kinds": tuple(body.hint_kinds)})
    with connect() as conn:
        try:
            out = _loop(conn).record_answer(e)
        except (KeyError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc
        conn.commit()
        return out


@router.get("/{learner_id}/state")
def state(learner_id: str, skill_id: str | None = None):
    with connect() as conn:
        loop = _loop(conn)
        now = _now(None)
        return loop.state(learner_id, skill_id, now) if skill_id else loop.states(learner_id, now)


@router.get("/{learner_id}/behaviour")
def behaviour(learner_id: str):
    with connect() as conn:
        return _loop(conn).behaviour(learner_id, _now(None))


@router.get("/{learner_id}/reviews")
def due_reviews(learner_id: str):
    with connect() as conn:
        return _loop(conn).due_reviews(learner_id, _now(None))


@router.get("/{learner_id}/preview/{skill_id}")
def preview_question(learner_id: str, skill_id: str):
    with connect() as conn:
        return _loop(conn).preview_question(learner_id, skill_id, _now(None)).__dict__


@router.get("/{learner_id}/resources")
def resources(learner_id: str, skill_id: str, on_request: bool = False):
    """Learning resources for a skill now. Writes one 'shown' event per resource per day."""
    with connect() as conn:
        out = _loop(conn).recommend(learner_id, skill_id, _now(None), on_request=on_request)
        conn.commit()
        return out


@router.post("/resource-event")
def resource_event(body: ResourceEventIn):
    """Log what the learner did with a resource. Repeating the same event_id is a no-op."""
    if body.trigger not in _TRIGGERS:
        raise HTTPException(422, f"trigger must be one of {', '.join(_TRIGGERS)}")
    at = _now(body.at)
    event_id = body.event_id or hashlib.sha256(
        f"{body.learner_id}|{body.skill_id}|{body.resource_id}|{body.action}|{at.isoformat()}".encode()).hexdigest()
    ev = ResourceEvent(event_id=event_id, learner_id=body.learner_id, skill_id=body.skill_id,
                       resource_id=body.resource_id, trigger=body.trigger, action=body.action, at=at)
    with connect() as conn:
        try:
            logged = _loop(conn).log_resource_action(ev)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        conn.commit()
        return {"event_id": event_id, "logged": logged}


@router.post("/{learner_id}/weekly-plan")
def weekly_plan(learner_id: str, body: WeeklyPlanIn):
    """Run the CoreLoop bridge using verified Prototype 2 calendar/course facts in the same database."""
    from psycopg.rows import tuple_row
    from experiments.core_loop_final.planner.engine import Engine
    from experiments.core_loop_final.planner.onboarding import Onboarding
    from experiments.core_loop_final.planner.weekly import WeekOptions

    with connect() as conn:
        conn.row_factory = tuple_row  # P2 reads tuples; PgStore's own reads explicitly request dict rows.
        loop = _loop(conn)
        onboarding = Onboarding(Engine(conn))
        options = WeekOptions.model_validate(body.week_options) if body.week_options is not None else None
        try:
            return loop.plan_week(onboarding, learner_id, _now(None), event_id=body.event_id,
                                  event=body.event, week_options=options, spent_minutes=body.spent_minutes,
                                  today_spent_minutes=body.today_spent_minutes, session_history=body.session_history,
                                  preset_override=body.preset_override, planning_options=body.planning_options)
        except (KeyError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc


@router.post("/{learner_id}/weekly-answer")
def weekly_answer(learner_id: str, body: WeeklyAnswerIn):
    """Record a completed learning event and replan in one transaction, preserving the original answer API."""
    from psycopg.rows import tuple_row
    from experiments.core_loop_final.planner.engine import Engine
    from experiments.core_loop_final.planner.onboarding import Onboarding
    from experiments.core_loop_final.planner.weekly import WeekOptions

    if body.answer.event_id != body.event_id:
        raise HTTPException(422, "answer event_id must match the replanning event_id")
    e = AnswerEvent(learner_id=learner_id, **{**body.answer.model_dump(), "at": _now(body.answer.at),
                                               "hint_kinds": tuple(body.answer.hint_kinds)})
    with connect() as conn:
        conn.row_factory = tuple_row
        loop = _loop(conn)
        onboarding = Onboarding(Engine(conn))
        try:
            options = WeekOptions.model_validate(body.week_options) if body.week_options is not None else None
            return loop.answer_and_replan(onboarding, e, week_options=options,
                                          session_history=body.session_history,
                                          preset_override=body.preset_override,
                                          planning_options=body.planning_options)
        except (KeyError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc


@router.put("/{learner_id}/exams")
def save_exams(learner_id: str, body: ExamTimetableIn):
    """Replace the learner's exam timetable. Times without a zone are the academic calendar's local time (what a
    student types). Courses must have topics in the KG."""
    from .revision import Exam

    try:
        exams = [Exam(id=e.id, course_id=e.course_id, starts_at=_local(e.starts_at), ends_at=_local(e.ends_at))
                 for e in body.exams]
    except ValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    with connect() as conn, _kg() as kg:
        known = {c for c in {e.course_id for e in exams} if kg.course_skills(c)}
        try:
            out = _loop(conn).save_exam_timetable(learner_id, exams, body.target_grade, _now(None),
                                                  known_courses=known)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        conn.commit()
        return out


@router.get("/{learner_id}/exams")
def get_exams(learner_id: str):
    with connect() as conn:
        return _loop(conn).exam_timetable(learner_id)


@router.post("/{learner_id}/revision-plan")
def revision_plan(learner_id: str, body: RevisionPlanIn):
    """Day-by-day revision plan for the learner's saved exams. Read-only."""
    from .revision import course_topics

    with connect() as conn, _kg() as kg:
        try:
            return _loop(conn).revision_plan_for(
                learner_id, _local(_now(body.at)), lambda ids: course_topics(kg, ids), prereqs_fn=kg.prereqs,
                availability=body.available_minutes_by_date, target_grade=body.target_grade)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


@router.post("/admin/nightly")
def run_nightly():
    with connect() as conn:
        out = nightly.run_all(PgStore(conn))
        conn.commit()
        return out
