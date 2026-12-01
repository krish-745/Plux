"""POST /api/plux/turn (contract docs/architecture/v2-contracts-2026-12-01.md §3.1): an event stream, one JSON object
per `data:` line: status, text, tool, show, resume, done. After the stream opens, a failure is `done` with
fallback true, never an HTTP error."""
from __future__ import annotations

import json
from typing import Iterator, Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .agent import TurnIn, run_turn

router = APIRouter(prefix="/api/plux", tags=["plux"])


class TurnBody(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    text: str = Field(max_length=4000)
    session_id: str | None = None
    lane: Literal["main", "side"] | None = None
    page: dict = Field(default_factory=dict)


def _ev(kind: str, **data) -> str:
    return f"data: {json.dumps({'type': kind, **data}, ensure_ascii=False)}\n\n"


def events(body: TurnBody) -> Iterator[str]:
    yield _ev("status", line="Thinking")
    ctx = {"page": body.page, "btw": body.lane == "side"}
    try:
        out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane=body.lane,
                              session_id=body.session_id))
    except Exception:  # noqa: BLE001 - never an error after the stream opens
        yield _ev("text", delta="I'll have that in a moment. Ask me again.")
        yield _ev("done", turn_id=None, lane=body.lane or "main", cites=[], fallback=True)
        return
    for c in out.calls:
        yield _ev("tool", name=c["name"], result=c["result"])
    for s in out.shows:
        yield _ev("show", kind=s["kind"], data=s["data"])
    for s in out.sentences:
        yield _ev("text", delta=s + " ")
    if out.lane == "side":
        yield _ev("resume")
    yield _ev("done", turn_id=out.turn_id, lane=out.lane, cites=out.cites, fallback=out.fallback_used)


@router.post("/turn")
def turn(body: TurnBody) -> StreamingResponse:
    return StreamingResponse(events(body), media_type="text/event-stream")
