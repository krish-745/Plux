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

from . import calls, explain, guard, lanes, paths, persona, prompt, tools, validate
from .stores import SeedStores, Stores, is_yes
from .ledger import DEFAULT, DbLedger, MemoryLedger

SENTENCE = re.compile(r"(?<=[.?!])\s+")
RETRYABLE = {"rate_limit", "outage", "bad_json"}
NO_NOTES = "I don't have notes on that, so I won't guess."
CLAIM_RULES = {"prerequisite", "course", "count", "proof", "numbers"}
CITE = re.compile(r"\[([A-Za-z0-9_.:\-]{1,64})\]")
CHECK_LINE = "Here's your check. The question is just as it's stored; take your time."
HINTS_ONLY = ("A practice question is on screen. Give a hint or explain the idea; never give or confirm its "
              "answer.")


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
    card: dict | None = None                              # path A: what answering the change card did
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


def run_turn(inp: TurnIn, model: Any = None, ledger: MemoryLedger | DbLedger | None = None,
             sleep: Callable[[float], None] = time.sleep, stores: Stores | None = None) -> TurnOut:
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
    stores = stores if stores is not None else SeedStores()
    open_card = None
    if paths.YES_NO.match(inp.text or "") and not (page.get("proposal_id") or page.get("change_card")):
        open_card = stores.open_card(inp.student_id)  # a typed yes/no answers the card waiting in the database
    picked = paths.pick(inp.text, {**ctx, "lane": lane, "open_card": open_card})
    out = TurnOut(turn_id=uuid.uuid4().hex[:12], lane=lane, offered=offered, persona_sha=persona.load().sha,
                  path=picked.path)
    if lane == "side":
        out.resume_beat = page.get("beat")

    if verdict.reply is not None:
        out.guard, out.sentences = verdict.category, [verdict.reply]
        out.ms = int((time.monotonic() - started) * 1000)
        return out

    if picked.path == "A":  # a tap, or yes/no on an open card: code answers it, no model call (ARCHITECTURE §4.2)
        tap = ctx.get("tap") or {}
        pid = tap.get("proposal_id") or page.get("proposal_id") or page.get("change_card") or open_card
        out.card = stores.answer_card(inp.student_id, pid, is_yes(inp.text, tap or None))
        out.sentences = [out.card["line"]]
        out.ms = int((time.monotonic() - started) * 1000)
        return out

    # The label adds context; the agent still answers (G-1). B: the engine's answer. C: notes to cite. E: hints only.
    fixed, notes, extra = None, [], {}
    if picked.path == "B":
        fixed = stores.fixed(inp.student_id, inp.text, page)
        extra["Code's answer (word this; add nothing it doesn't say)"] = {"facts": fixed["facts"],
                                                                         "plain": fixed["template"]}
    elif picked.path == "C":
        notes = stores.ground(inp.student_id, inp.text, picked.topic)
        extra["Notes you may cite by id"] = notes or "(none found: say you don't have notes on it)"
    elif picked.path == "E" and page.get("practice_question"):
        extra["Practice question"] = HINTS_ONLY

    shared = stores.context(inp.student_id, inp.text, page, picked.topic) if lane != "offrecord" else {}
    mems = ledger.memories(inp.student_id)
    tc = tools.Ctx(inp.student_id, lane, untrusted, page, mems, stores=stores, text=inp.text)
    text = re.sub(r"^\s*/btw\s*", "", inp.text, flags=re.I)
    index = "\n".join(memory.index(mems))
    messages = [{"role": "system", "content": prompt.system_prompt(lane)},
                {"role": "user", "content": prompt.user_block(text, ctx, index, inp.untrusted_text, lane, extra,
                                                              shared)}]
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
            if name == "start_check" and result.get("shown"):  # 04h: the question shows as stored and the turn ends
                reply = CHECK_LINE
                break
            continue
        reply = (step.get("text") or "").strip()
        if not reply:
            failed = True

    said_blocked = explain.sentences(results)  # B-2a.9: a blocked change names its rule and best valid option
    if failed:
        out.fallback_used = True
        out.sentences = said_blocked or [fixed["template"] if fixed else _fallback_line(lane, page)]
        try:  # the exchange is kept; the turn's staged writes are dropped (R08)
            ledger.commit([], turn=_turn_row(inp, out, "template"))
        except Exception:  # noqa: BLE001
            pass
    else:
        vctx = {"tool_results": results + ([fixed["facts"]] if fixed else []) + ([{"notes": notes}] if notes else []),
                "student_text": inp.text}
        citable = {n["id"] for n in notes} | set(tc.cites)
        vctx.update(citable=citable, item_id=page.get("practice_question"),
                    change_applied=False)  # an agent turn never applies a change (path A does, in code)
        for s in (x.strip() for x in SENTENCE.split(reply) if x.strip()):
            r = validate.check("sentence", s, vctx)
            if r["ok"]:
                out.sentences.append(s)
                continue
            out.blocked.append({"validator": r["rule"], "sentence": s, "detail": r["detail"]})
            if r["rule"] in CLAIM_RULES and validate.BACK_OFF not in out.sentences:
                out.sentences.append(validate.BACK_OFF)
        if said_blocked:  # code's words first; the model's checked sentences after, minus repeats
            out.sentences = said_blocked + [s for s in out.sentences if s not in said_blocked]
        if not out.sentences:
            out.sentences = [NO_NOTES if lane == "side" else _fallback_line(lane, page)]
        try:  # B-2a.7: the turn's rows and writes in one transaction; a failure leaves none of them
            out.writes = ledger.commit(tc.staged, turn=_turn_row(inp, out, "llm"))
        except Exception:  # noqa: BLE001 - the student never sees this; nothing was saved
            from prototype.api import degraded
            degraded.note("ledger", "commit_failed")
            out.writes, out.fallback_used = [], True
            out.sentences, tc.shows = [_fallback_line(lane, page)], []
        for w in out.writes:  # a card the student decides on (proposals.create's card), shown under the reply
            card = (w.get("result") or {}).get("card")
            if w["kind"] == "change" and card:
                tc.shows.append({"kind": "change", "data": card})
        out.shows = tc.shows
        out.cites = sorted({c for s in out.sentences for c in CITE.findall(s)} & citable) or tc.cites
    out.ms = int((time.monotonic() - started) * 1000)
    return out


def _turn_row(inp: TurnIn, out: TurnOut, source: str) -> dict:
    return {"student_id": inp.student_id, "session_id": inp.session_id, "text": inp.text or "",
            "intent": f"plux:{out.path}", "reply": " ".join(out.sentences), "source": source, "ms": out.ms,
            "detail": {"lane": out.lane, "path": out.path, "calls": [c["name"] for c in out.calls],
                       "blocked": [b["validator"] for b in out.blocked]}}


def _default_model(lane: str):
    from .door import model_for
    return model_for(lane)
