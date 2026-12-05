"""HTTP surface, ready to mount on the unified backend: `app.include_router(router)` (prefix /api/core-loop).
Each request opens one connection (DATABASE_URL, as the rest of the base) and one CoreLoop, so it sees the versions
active at that moment. The nightly job is exposed for the admin lab; the base's job worker can call
`nightly.run_all` instead (see jobs.py).
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import nightly
from .core import AnswerEvent, Item
from .engine import CoreLoop
from .store import PgStore, connect

router = APIRouter(prefix="/api/core-loop", tags=["core-loop"])


def _loop(conn) -> CoreLoop:
    return CoreLoop(PgStore(conn))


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


def _now(at: datetime | None) -> datetime:
    at = at or datetime.now(UTC)
    return at if at.tzinfo else at.replace(tzinfo=UTC)


@router.post("/items")
def register_items(items: list[ItemIn]):
    with connect() as conn:
        n = _loop(conn).register_items([Item(**i.model_dump()) for i in items])
        conn.commit()
        return {"registered": len(items), "new": n}


@router.get("/{learner_id}/next")
def next_question(learner_id: str, skill_id: str):
    with connect() as conn:
        d = _loop(conn).next_question(learner_id, skill_id, _now(None))
        conn.commit()
        return d.__dict__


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


@router.get("/{learner_id}/reviews")
def due_reviews(learner_id: str):
    with connect() as conn:
        return _loop(conn).due_reviews(learner_id, _now(None))


@router.post("/admin/nightly")
def run_nightly():
    with connect() as conn:
        out = nightly.run_all(PgStore(conn))
        conn.commit()
        return out
