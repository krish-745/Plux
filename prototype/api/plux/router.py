"""POST /api/plux/turn (contract docs/architecture/v2-contracts-2026-12-01.md §3.1): an event stream, one JSON object
per `data:` line: status, text, tool, show, resume, done; with `voice`, also reflex (first) and say {say, ref}.
POST /api/plux/heard trims a voiced reply to what was heard after a barge-in. After the stream opens, a failure is `done` with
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
    # 6 Dec (PRD v2 §3.4): how the words arrived and whether the reply is spoken. The browser turns speech into text
    # (Parakeet, VOX-06), so a spoken turn is text plus mode. `voice` adds a `reflex` event first (R-101) and one `say`
    # event {say, ref} per reply sentence; the client plays each ref from GET /api/students/{sid}/speech/tts.
    mode: Literal["type", "ptt", "call"] = "type"
    voice: bool = False


def _ev(type_: str, **data) -> str:
    return f"data: {json.dumps({'type': type_, **data}, ensure_ascii=False)}\n\n"


def _source(fallback: bool) -> dict:
    """6 Dec (audit): the same keys as the cutover's _plux_reply in main.py, so the client can tell a stand-in, an
    LLM_FAKE reply and a real one apart: source "fallback", "fake" or "agent", and fake true while LLM_FAKE is on."""
    fake = bool(get_door_settings().llm_fake)
    return {"source": "fallback" if fallback else ("fake" if fake else "agent"), "fake": fake}


REFLEX_KEYS = ("reflex.one_moment", "reflex.thinking", "reflex.got_it", "reflex.let_me_see")


def reflex_ref(text: str) -> str:
    """R-101: a fixed line from the phrase bank (speech/lines.py), true whatever the answer is. Picked by the
    question so it varies but a retry hears the same one."""
    return "tpl:" + REFLEX_KEYS[sum(map(ord, text)) % len(REFLEX_KEYS)]


def _say_events(sid: str, turn_id: str | None, sentences: list[str]) -> Iterator[str]:
    """One `say` per spoken sentence, stored first so the voice says only server-held text (§5.3). A failed store
    (database down) leaves the reply as captions only (VOX-05)."""
    if not turn_id or not sentences:
        return
    try:
        from prototype.api.speech import spoken
        said = spoken.put_text(f"turn:p{turn_id}", sid, " ".join(sentences))
    except Exception:  # noqa: BLE001
        return
    for s in said:
        yield _ev("say", say=s["say"], ref=s["ref"])


def events(body: TurnBody) -> Iterator[str]:
    deep = bool(body.deeper_of) and body.lane != "side" and not body.off_record
    # off the record nothing is stored, so nothing is spoken by reference: captions only
    # a deeper pass on a spoken turn speaks its better answer too, under its own refs (no reflex: Plux already spoke)
    voice = body.voice and not body.off_record
    yield _ev("status", line="Searching your notes" if deep else "Thinking")
    if voice and not deep and body.mode != "type" and body.text.strip():
        yield _ev("reflex", ref=reflex_ref(body.text))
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
        yield from _deep_events(out, body.student_id if voice else None, body.deeper_of)
        if thread and out.improved:  # after the last yield: a Stop closes the stream and this never runs
            chat_store.revise(thread["id"], body.deeper_of, " ".join(out.sentences), cites=out.cites,
                              sources=out.sources)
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
    if voice:
        yield from _say_events(body.student_id, out.turn_id, out.sentences)
    if out.lane == "side":
        yield _ev("resume")
    if out.roleplay:  # turns left, or how it ended and the transcript's hand-off to grade_open
        yield _ev("roleplay", **out.roleplay)
    yield _ev("done", turn_id=out.turn_id, lane=out.lane, cites=out.cites, sources=out.sources,
              fallback=out.fallback_used, **_source(out.fallback_used), context=room(out.context), remembered=out.remembered,
              thread_id=str(ctx["thread_id"]) if ctx.get("thread_id") else None, deeper=out.deeper)


def _deep_events(out, voice_sid: str | None = None, first: str | None = None) -> Iterator[str]:
    """The deeper pass's stream: its words only when they cite a note (`improved`); else no text, and the dock keeps
    the first reply. On a spoken turn (`voice_sid`), the better answer's say lines too, stored as `turn:p<first>d:<n>`."""
    if out.improved:
        for c in out.calls:
            yield _ev("tool", name=c["name"], result=c["result"])
        for s in out.sentences:
            yield _ev("text", delta=s + " ")
        if voice_sid and first:
            yield from _say_events(voice_sid, f"{first}d", out.sentences)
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


class HeardBody(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    turn_id: str = Field(min_length=1, max_length=64)
    upto: int = Field(ge=0, le=500)   # say lines fully played before the student talked over Plux


@router.post("/heard")
def heard(body: HeardBody) -> dict:
    """Barge-in (R-102): the stored reply becomes what the student heard. Talk and Arena call it when they cut Plux
    off; `stored` false means nothing matched (off the record, or a turn that was never voiced)."""
    return {"stored": chat_store.cut_to_heard(body.student_id, body.turn_id, body.upto)}


@router.post("/turn")
def turn(body: TurnBody) -> StreamingResponse:
    return StreamingResponse(events(body), media_type="text/event-stream")
