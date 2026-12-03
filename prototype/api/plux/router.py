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
from . import validate
from .ledger import DbLedger
from .stores import BaseStores

router = APIRouter(prefix="/api/plux", tags=["plux"])


class TurnBody(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    text: str = Field(max_length=4000)
    session_id: str | None = None
    lane: Literal["main", "side"] | None = None
    page: dict = Field(default_factory=dict)
    tap: dict | None = None                       # path A from a button: {action: approve|decline, proposal_id}
    off_record: bool = False                      # T154: served by offrecord.py, nothing stored
    off_record_id: str | None = Field(default=None, max_length=64)


def _ev(kind: str, **data) -> str:
    return f"data: {json.dumps({'type': kind, **data}, ensure_ascii=False)}\n\n"


def _off_record(body: TurnBody) -> Iterator[str]:
    """Off the record (T154, the tech lead's handoff of 3 Dec): the same module the Professor uses. Card only, no tools,
    kept in process memory only; its model calls run inside call_meta(off_record=True)."""
    from prototype.api import offrecord
    from prototype.api.engine import world
    try:
        r = offrecord.turn(world(), body.student_id, body.text, body.off_record_id)
        yield _ev("text", delta=r.get("text", ""))
        yield _ev("done", turn_id=None, lane="offrecord", cites=[], fallback=r.get("source") != "model")
    except Exception:  # noqa: BLE001 - never an error after the stream opens
        yield _ev("text", delta="I'll have that in a moment. Ask me again.")
        yield _ev("done", turn_id=None, lane="offrecord", cites=[], fallback=True)


def events(body: TurnBody) -> Iterator[str]:
    yield _ev("status", line="Thinking")
    if body.off_record:
        yield from _off_record(body)
        return
    validate.use_db(True)  # the app's claim check reads the graph tables
    ctx = {"page": body.page, "btw": body.lane == "side", **({"tap": body.tap} if body.tap else {})}
    try:
        out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane=body.lane,
                              session_id=body.session_id), stores=(st := BaseStores()), ledger=DbLedger(st))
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
