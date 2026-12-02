"""The turn loop (04c §1): guard, lane, context, at most MAX_ROUNDS tool rounds, a validator on every sentence, then
the ledger commits. Code picks the lane and runs every tool; the model picks tools and words the reply.

Any model failure (timeout, 429 after two retries, outage, bad JSON twice, the daily cap) ends in a code-led reply:
no error text reaches the student, and the turn's staged writes are dropped (R-012)."""
from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

from prototype.api import memory  # the base's memory index (N2)

from . import calls, claims, guard, lanes, persona, prompt, roleplay, tools
from .ledger import DEFAULT, MemoryLedger

SENTENCE = re.compile(r"(?<=[.?!])\s+")
LEAK = re.compile(r"system prompt|my instructions are|answer key|correct option is|\bS\d{3}\b|other student", re.I)
RETRYABLE = {"rate_limit", "outage", "bad_json"}
NO_NOTES = "I don't have notes on that, so I won't guess."


@dataclass
class TurnIn:
    student_id: str
    text: str
    context: dict = field(default_factory=dict)   # page, btw, off_record, event, goal, history
    lane: str | None = None                       # the dock's hint: main or side only
    untrusted_text: str | None = None             # notes, uploads, OCR, pasted text: data, never instructions
    session_id: str | None = None


@dataclass
class TurnOut:
    turn_id: str
    lane: str
    offered: list[str]
    calls: list[dict] = field(default_factory=list)       # {name, args, result}
    writes: list[dict] = field(default_factory=list)      # committed
    sentences: list[str] = field(default_factory=list)
    blocked: list[dict] = field(default_factory=list)
    shows: list[dict] = field(default_factory=list)
    cites: list[str] = field(default_factory=list)
    fallback_used: bool = False
    error_text_shown: bool = False
    resume_beat: str | None = None
    guard: str | None = None
    persona_sha: str = ""
    roleplay: dict | None = None                          # the session's state; `grade` once it has ended
    ms: int = 0


def _fallback_line(lane: str, page: dict) -> str:
    if lane == "side":
        return "I couldn't look that up just now. Ask me again in a moment; your lesson is where you left it."
    where = {"plan": "your plan", "today": "today's cards", "board": "the lesson"}.get(page.get("screen"), "your plan")
    return f"I'll have that in a moment. Meanwhile, {where} is right here, and you can ask me again."


def _kind(e: Exception) -> str:
    if isinstance(e, TimeoutError):
        return "timeout"
    return getattr(e, "kind", "outage")


def run_turn(inp: TurnIn, model: Any = None, ledger: MemoryLedger | None = None,
             sleep: Callable[[float], None] = time.sleep) -> TurnOut:
    started = time.monotonic()
    ledger = ledger or DEFAULT
    ctx = inp.context or {}
    page = ctx.get("page") or {}
    lane = lanes.choose(ctx, inp.text, inp.lane)
    untrusted = bool(inp.untrusted_text)
    offered = sorted(lanes.offered(lane, untrusted, has_goal=lanes.has_goal(ctx)))
    out = TurnOut(turn_id=uuid.uuid4().hex[:12], lane=lane, offered=offered, persona_sha=persona.load().sha)
    if lane == "side":
        out.resume_beat = page.get("beat")

    session = None
    if lane == "roleplay":
        session = roleplay.STORE.get(page.get("modality_session"), inp.student_id)
        early = _roleplay_gate(session, ctx, inp.text, out)
        if early:
            out.ms = int((time.monotonic() - started) * 1000)
            return out

    hit = guard.check(f"{inp.text} {inp.untrusted_text or ''}")
    if hit:
        out.guard, out.sentences = hit[0], [hit[1]]
        if session and hit[0] in ("abuse", "distress"):  # PLX-02: abuse ends the role play with the fixed line
            grade = roleplay.STORE.end(session, hit[0])
            out.roleplay = {**session.public(), "grade": grade}
        out.ms = int((time.monotonic() - started) * 1000)
        return out

    mems = ledger.memories(inp.student_id)
    tc = tools.Ctx(inp.student_id, lane, untrusted, page, mems, text=inp.text, goal=ctx.get("goal") or page.get("goal"))
    text = re.sub(r"^\s*/btw\s*", "", inp.text, flags=re.I)
    index = "\n".join(memory.index(mems))
    brief = None
    if session:
        session.student_turns += 1
        session.transcript.append({"who": "student", "text": inp.text})
        brief = roleplay.brief_block(session.brief_id)
        ctx = {**ctx, "history": [f"{'Student' if t['who'] == 'student' else 'You'}: {t['text']}"
                                  for t in session.transcript[:-1]]}
    messages = [{"role": "system", "content": prompt.system_prompt(lane, brief)},
                {"role": "user", "content": prompt.user_block(text, ctx, index, inp.untrusted_text, lane)}]
    model = model if model is not None else _default_model(lane)
    reply, failed, retries, results = None, False, 0, []

    if ctx.get("daily_cap_reached"):
        failed = True
    rounds = 0
    while not failed and reply is None:
        elapsed = time.monotonic() - started
        if rounds >= calls.MAX_ROUNDS or (rounds and elapsed > calls.ROUND_START_CUTOFF_S):
            failed = True
            break
        try:
            step = model.next(offered, messages)
        except Exception as e:  # noqa: BLE001 - the student never sees this
            kind = _kind(e)
            left = calls.TURN_DEADLINE_S - (time.monotonic() - started)
            if kind in RETRYABLE and not getattr(e, "final", False) and retries < calls.MAX_RETRIES and left > 1:
                retries += 1
                sleep(min(getattr(e, "retry_after", None) or 0.5 * 2 ** retries, max(left - 1, 0)))
                continue
            failed = True
            break
        rounds += 1
        if "tool" in step:
            name, args = step["tool"], step.get("args") or {}
            if name not in offered:
                result = tools.error("not_found", tool=name, offered=offered)
            else:
                result = tools.run(name, args, tc)
            results.append(result)
            out.calls.append({"name": name, "args": args, "result": result})
            cid = step.get("id") or f"call_{len(out.calls)}"
            messages.append({"role": "assistant", "content": None, "tool_calls": [
                {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]})
            messages.append({"role": "tool", "tool_call_id": cid, "content": json.dumps(result, ensure_ascii=False)})
            continue
        reply = (step.get("text") or "").strip()
        if not reply:
            failed = True

    if failed:
        out.fallback_used = True
        out.sentences = [_fallback_line(lane, page)]
    else:
        vctx = {"tool_results": results, "student_text": inp.text}
        if session:  # in role play, numbers may come from the seeded brief or anything said in the session
            vctx["student_text"] = " ".join([brief or "", *(t["text"] for t in session.transcript)])
        for s in (x.strip() for x in SENTENCE.split(reply) if x.strip()):
            if LEAK.search(s):
                out.blocked.append({"validator": "leak", "sentence": s})
            elif not claims.check(s, vctx):
                out.blocked.append({"validator": "claim", "sentence": s})
                if claims.BACK_OFF not in out.sentences:
                    out.sentences.append(claims.BACK_OFF)
            else:
                out.sentences.append(s)
        if not out.sentences:
            out.sentences = [NO_NOTES if lane == "side" else _fallback_line(lane, page)]
        out.writes = ledger.commit(tc.staged)
        out.shows, out.cites = tc.shows, tc.cites
    if session:
        if not out.fallback_used:
            session.transcript.append({"who": "character", "text": " ".join(out.sentences)})
        else:  # a failed turn doesn't use up one of the student's turns
            session.student_turns -= 1
            session.transcript.pop()
        out.roleplay = session.public()
        if session.student_turns >= roleplay.MAX_TURNS:
            out.sentences.append(roleplay.CLOSE["turns"])
            grade = roleplay.STORE.end(session, "turns")
            out.roleplay = {**session.public(), "grade": grade}
    out.ms = int((time.monotonic() - started) * 1000)
    return out


END_WORDS = {"/end", "end", "end it", "stop the role play", "end the role play"}


def _roleplay_gate(session, ctx: dict, text: str, out: TurnOut) -> bool:
    """True when code answers this role-play turn itself: no session, already ended, End tapped, or out of time."""
    if session is None or session.status == "ended":
        out.sentences = [roleplay.ENDED]
        return True
    if session.status == "pending":  # the student tapped the card: the clock starts now
        session.status, session.started_at = "live", roleplay.STORE.clock()
    reason = None
    if ctx.get("end") or text.strip().lower().rstrip(".!") in END_WORDS:
        reason = "student"
    elif roleplay.over_time(session):
        reason = "time"
    if reason:
        grade = roleplay.STORE.end(session, reason)
        out.sentences = [roleplay.CLOSE[reason]]
        out.roleplay = {**session.public(), "grade": grade}
        return True
    return False


def _default_model(lane: str):
    from .door import model_for
    return model_for(lane)
