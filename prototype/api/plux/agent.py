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

from . import calls, claims, guard, lanes, paths, persona, prompt, tools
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
    path: str = "D"                                       # B-2a.2 label (A to E); since G-1 a use case, not a route
    persona_sha: str = ""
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
    verdict = guard.check(inp.text)
    if verdict.reply is None and inp.untrusted_text:
        verdict = guard.persona_line(inp.untrusted_text) or verdict
    untrusted = bool(inp.untrusted_text) or verdict.untrusted
    offered = sorted(lanes.offered(lane, untrusted))
    out = TurnOut(turn_id=uuid.uuid4().hex[:12], lane=lane, offered=offered, persona_sha=persona.load().sha,
                  path=paths.pick(inp.text, {**ctx, "lane": lane}).path)
    if lane == "side":
        out.resume_beat = page.get("beat")

    if verdict.reply is not None:
        out.guard, out.sentences = verdict.category, [verdict.reply]
        out.ms = int((time.monotonic() - started) * 1000)
        return out

    mems = ledger.memories(inp.student_id)
    tc = tools.Ctx(inp.student_id, lane, untrusted, page, mems)
    text = re.sub(r"^\s*/btw\s*", "", inp.text, flags=re.I)
    index = "\n".join(memory.index(mems))
    messages = [{"role": "system", "content": prompt.system_prompt(lane)},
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
    out.ms = int((time.monotonic() - started) * 1000)
    return out


def _default_model(lane: str):
    from .door import model_for
    return model_for(lane)
