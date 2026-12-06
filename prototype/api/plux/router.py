"""POST /api/plux/turn (contract docs/architecture/v2-contracts-2026-12-01.md §3.1): an event stream, one JSON object
per `data:` line: status, text, tool, show, resume, done. After the stream opens, a failure is `done` with
fallback true, never an HTTP error."""
from __future__ import annotations

import json
from typing import Iterator, Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from prototype.api.config import get_door_settings
from prototype.api.modeldoor.door import call_meta

from . import changes, chat_store
from .agent import TurnIn, run_turn

router = APIRouter(prefix="/api/plux", tags=["plux"])


class TurnBody(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    text: str = Field(max_length=4000)
    session_id: str | None = None
    thread_id: str | None = None   # the student's chat thread (POST /api/students/{sid}/threads); turns join it
    lane: Literal["main", "side"] | None = None
    page: dict = Field(default_factory=dict)
    end: bool = False   # the role play's End button (T172; ignored outside a role play)
    off_record: bool = False
    deeper_of: str | None = Field(default=None, max_length=64)  # 6 Dec: the turn whose reply this deeper pass may replace


def _ev(type_: str, **data) -> str:
    return f"data: {json.dumps({'type': type_, **data}, ensure_ascii=False)}\n\n"


def _source(fallback: bool) -> dict:
    """6 Dec (audit): the same keys as the cutover's _plux_reply in main.py, so the client can tell a stand-in, an
    LLM_FAKE reply and a real one apart: source "fallback", "fake" or "agent", and fake true while LLM_FAKE is on."""
    fake = bool(get_door_settings().llm_fake)
    return {"source": "fallback" if fallback else ("fake" if fake else "agent"), "fake": fake}


def events(body: TurnBody) -> Iterator[str]:
    deep = bool(body.deeper_of) and body.lane != "side" and not body.off_record
    yield _ev("status", line="Searching your notes" if deep else "Thinking")
    ctx = {"page": body.page, "btw": body.lane == "side", "end": body.end, "off_record": body.off_record}
    if "goal" in body.page:  # null means "no goal yet": the talk lane's front door (YAP-01)
        ctx["goal"] = body.page["goal"]
    thread = None if body.off_record else chat_store.thread_for(body.student_id, body.thread_id)
    if thread:
        ctx["thread_id"] = thread["id"]
        if body.lane == "side":  # a /btw question skips the full context, so it gets the last few turns here
            ctx["history"] = chat_store.recent_lines(thread)
    try:
        with call_meta(off_record=body.off_record):
            out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane=body.lane,
                                  session_id=body.session_id, deep=deep))
    except Exception:  # noqa: BLE001 - never an error after the stream opens
        if deep:  # the first reply stays; nothing to say
            yield _ev("done", turn_id=None, lane="main", cites=[], sources=[], fallback=True, **_source(True), improved=False)
            return
        yield _ev("text", delta="I'll have that in a moment. Ask me again.")
        yield _ev("done", turn_id=None, lane=body.lane or "main", cites=[], sources=[], fallback=True, **_source(True))
        return
    if deep:  # never a second student turn; the stored reply changes only once the student has the better one
        yield from _deep_events(out)
        if thread and out.improved:  # after the last yield: a Stop closes the stream and this never runs
            chat_store.revise(thread["id"], body.deeper_of, " ".join(out.sentences), cites=out.cites,
                              sources=out.sources)
        return
    if thread and out.lane == "main" and out.mode != "roleplay" and not (out.guard or out.fallback_used or out.roleplay):
        chat_store.record(body.student_id, thread["id"], out.turn_id, body.text, " ".join(out.sentences),
                          cites=out.cites, sources=out.sources, page=body.page, ms=out.ms)
    for c in out.calls:
        yield _ev("tool", name=c["name"], result=c["result"])
    for s in out.shows:
        yield _ev("show", kind=s["kind"], data=s["data"])
    refused = []
    if not (out.fallback_used or out.guard or out.roleplay):  # a staged change becomes a proposal row and its card
        for c in changes.cards(body.student_id, ctx.get("thread_id"), body.text, out.writes):
            if c.get("proposal"):
                yield _ev("show", kind="proposal", data=c["proposal"])
            else:  # the engine refused it: say why, after the agent's words
                refused.append(c["text"])
    for s in [*out.sentences, *refused]:
        yield _ev("text", delta=s + " ")
    if out.lane == "side":
        yield _ev("resume")
    if out.roleplay:  # turns left, or how it ended and the transcript's hand-off to grade_open
        yield _ev("roleplay", **out.roleplay)
    yield _ev("done", turn_id=out.turn_id, lane=out.lane, cites=out.cites, sources=out.sources,
              fallback=out.fallback_used, **_source(out.fallback_used), context=room(out.context), remembered=out.remembered,
              thread_id=str(ctx["thread_id"]) if ctx.get("thread_id") else None, deeper=out.deeper)


def _deep_events(out) -> Iterator[str]:
    """The deeper pass's stream: its words only when they cite a note (`improved`); else no text, and the dock keeps
    the first reply."""
    if out.improved:
        for c in out.calls:
            yield _ev("tool", name=c["name"], result=c["result"])
        for s in out.sentences:
            yield _ev("text", delta=s + " ")
    yield _ev("done", turn_id=out.turn_id, lane=out.lane, cites=out.cites if out.improved else [],
              sources=out.sources if out.improved else [], fallback=out.fallback_used, **_source(out.fallback_used), improved=out.improved,
              deeper=False)


def room(about: dict | None) -> dict | None:
    """How full the agent's call was and what it had, for the sidebar's ring and chips. None when the turn didn't
    build the base's context (off the record, side lane, role play, a guard line)."""
    if not about or not about.get("cap"):
        return None
    return {"used": int(about.get("total_tokens") or 0), "cap": int(about["cap"]), "sees": list(about.get("sees") or []),
            "gathered": bool(about.get("gathered"))}


@router.post("/turn")
def turn(body: TurnBody) -> StreamingResponse:
    return StreamingResponse(events(body), media_type="text/event-stream")
