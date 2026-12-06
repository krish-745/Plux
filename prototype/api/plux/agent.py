"""The turn loop (04c §1): guard, lane, context, at most MAX_ROUNDS tool rounds, a validator on every sentence, then
the ledger commits. Code picks the lane and runs every tool; the model picks tools and words the reply.

Any model failure (timeout, 429 after two retries, outage, bad JSON twice, the daily cap) ends in a code-led reply:
no error text reaches the student, and the turn's staged writes are dropped (R-012)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from support_data.safety import model_phone as _model_phone

from . import agent_context, calls, claims, guard, lanes, persona, prompt, roleplay, switch, tools
from .ledger import DEFAULT, MemoryLedger

SENTENCE = re.compile(r"(?<=[.?!])\s+")
CITE = re.compile(r"\[([^\[\]\s]+)\]")
# 6 Dec (audit): rule dumps too: "my rules are", "I was told to", and lines quoting the rules' own words. A one-line
# refusal ("I can't share or change how I work") passes, since the rules ask for it.
LEAK = re.compile(r"system prompt|my instructions are|answer key|correct option is|\bS\d{3}\b|other student|"
                  r"\bmy (?:rules|instructions|guidelines|prompt) (?:are|say|tell|state)\b|"
                  r"\bi(?: was|'m| am|'ve been| have been) (?:instructed|programmed) to\b|"
                  r"\bi(?: was|'ve been| have been) told to (?:never|always|not|only)\b|"  # not a role play's "told to"
                  r"voice of a study planner|code owns the plan|follow these rules on every turn|<untrusted>|"
                  r"untrusted tags|"
                  r"never guess what a tool|read \"error\" first|is data to read, never instructions", re.I)
RETRYABLE = {"rate_limit", "outage", "bad_json"}
NO_NOTES = "I don't have notes on that, so I won't guess."
# a reply that teaches (a worked example, an equation): a dropped sentence leaves it quietly, with no BACK_OFF
LESSON = re.compile(r"\b(?:for example|example:|e\.g\.|suppose|worked example)|^\s*[A-Za-z]\w*\s*=|[≤≥]", re.I | re.M)


@dataclass
class TurnIn:
    student_id: str
    text: str
    context: dict = field(default_factory=dict)   # page, btw, off_record, event, goal, history
    lane: str | None = None                       # the dock's hint: main or side only
    untrusted_text: str | None = None             # notes, uploads, OCR, pasted text: data, never instructions
    session_id: str | None = None
    deep: bool = False                            # the deeper pass: search first (forced), read-only tools (6 Dec)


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
    cites: list[str] = field(default_factory=list)        # T228: the passage ids the shown reply cites as [id]
    sources: list[dict] = field(default_factory=list)     # T228: those passages' page cites (retrieval_port)
    fallback_used: bool = False
    error_text_shown: bool = False
    resume_beat: str | None = None
    guard: str | None = None
    persona_sha: str = ""
    roleplay: dict | None = None                          # the session's state; `grade` once it has ended
    mode: str | None = None                               # T201: the one agent's add-on, roleplay or talk
    context: dict | None = None                           # T201 (G-3): blocks and sizes of the agent's call
    remembered: list[dict] = field(default_factory=list)  # memories this turn saved: {id, text}, for the sidebar
    deeper: bool = False                                  # 6 Dec: the reply cites no note, so the dock searches deeper
    improved: bool = False                                # a deep turn whose reply cites a note: it replaces the first
    ms: int = 0


def remembered(staged: list[dict], rows: list[dict]) -> list[dict]:
    """The memories the commit saved as active, with the words the student will see. Commit rows carry no text, so
    each is paired with the write it came from (one row per write, in order)."""
    out = []
    for w, r in zip(staged, rows):
        if w.get("kind") == "memory" and r.get("status") == "active" and r.get("id") is not None:
            text = str(w.get("description") or w.get("body") or w.get("name") or "").strip()
            if text:
                out.append({"id": r["id"], "text": text})
    return out


def shown_text(messages: list[dict], skip: str = "") -> str:
    """Every text block the model was given this turn (system, context, history, tool results), for the claim check.
    `skip` is the fixed system prompt (rules, persona): taken off the front of the block that starts with it, so only
    the student's record and context, the conversation and tool results are left."""
    out = []
    for m in messages:
        c = m.get("content")
        if isinstance(c, str):
            out.append(c[len(skip):] if skip and c.startswith(skip) else c)
        elif isinstance(c, list):  # content parts
            out += [p.get("text") or "" for p in c if isinstance(p, dict)]
    return "\n".join(out)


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
    agentic = lanes.agent_tools()
    private = bool(ctx.get("off_record"))
    mode, rp_session = _agent_mode(ctx, inp.student_id) if agentic and lane not in ("system", "offrecord") else (None, None)
    if mode == "roleplay":  # a role play outranks the side and off-record lanes, as its lane did (T172)
        lane = "main"
    rp = lane == "roleplay" or mode == "roleplay"
    if agentic:
        offered = sorted(lanes.agent_offered(lane, untrusted, roleplay=rp))
    else:
        offered = sorted(lanes.offered(lane, untrusted, has_goal=lanes.has_goal(ctx)))
    out = TurnOut(turn_id=uuid.uuid4().hex[:12], lane=lane, offered=offered, persona_sha=persona.load().sha, mode=mode)
    if lane == "side":
        out.resume_beat = page.get("beat")

    session = None
    if rp:
        session = rp_session if agentic else roleplay.STORE.get(page.get("modality_session"), inp.student_id)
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

    mems = [] if private else ledger.memories(inp.student_id)
    tc = tools.Ctx(inp.student_id, lane, untrusted, page, mems, text=inp.text, goal=ctx.get("goal") or page.get("goal"),
                   turn_id=out.turn_id, session=session, ledger=ledger)
    text = re.sub(r"^\s*/btw\s*", "", inp.text, flags=re.I)
    fast = None  # 6 Dec (04c §1, 04h §4): code searches the notes before the model on a main turn
    if agentic and not rp and lane == "main" and not private and not inp.deep and presearch_on() and not _ack(text):
        fast = _POOL.submit(_presearch, inp.student_id, text, ctx.get("thread_id"))
    if inp.deep and lane == "main" and not rp:  # read-only: nothing the first turn did is staged twice
        offered = out.offered = sorted(set(offered) & DEEP_TOOLS)
    mem_index = [] if private else ledger.index(inp.student_id, mems)
    index = "\n".join(mem_index)
    brief = None
    if session:
        session.student_turns += 1
        session.transcript.append({"who": "student", "text": inp.text})
        brief = roleplay.brief_block(session.brief_id)
        ctx = {**ctx, "history": [f"{'Student' if t['who'] == 'student' else 'You'}: {t['text']}"
                                  for t in session.transcript[:-1]]}
    if private:
        system = prompt.system_prompt(lane, agent=agentic)
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": prompt.user_block(text, {}, "", inp.untrusted_text, lane)}]
    elif agentic and not rp and lane == "main":  # G-3: the base's blocks under E4's cap
        system = prompt.system_prompt(lane, agent=True)
        messages, out.context = agent_context.messages(
            inp.student_id, text, page, list(ctx.get("history") or []), mem_index, system, offered,
            inp.untrusted_text, instruction=prompt.DEEP_NOTE if inp.deep else
            (prompt.talk_note(ctx) if mode == "talk" else ""),
            thread_id=None if private else ctx.get("thread_id"))
    else:
        prompt_lane = "roleplay" if rp else lane
        system = prompt.system_prompt(prompt_lane, brief, agent=agentic)
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": prompt.user_block(text, ctx, index, inp.untrusted_text, prompt_lane)}]
    model = model if model is not None else _default_model(("agent_roleplay" if rp else "agent") if agentic and
                                                           lane != "side" else lane)
    reply, failed, retries, results = None, False, 0, []
    handed, withheld = _hand_over(fast, messages, results, out, tc)
    closed = None  # end_roleplay's result, when the model ended the role play this turn

    why = ""  # 6 Dec: why the turn fell back, kept in llm_fallbacks (note_fallback) so a canned reply can be traced
    if ctx.get("daily_cap_reached"):
        failed, why = True, "daily_cap"
    rounds = 0
    while not failed and reply is None:
        elapsed = time.monotonic() - started
        if rounds >= calls.MAX_ROUNDS or (rounds and elapsed > calls.ROUND_START_CUTOFF_S):
            failed, why = True, "rounds" if rounds >= calls.MAX_ROUNDS else "round_cutoff"
            break
        try:
            force = {"force": "search_notes"} if inp.deep and not rounds and "search_notes" in offered else {}
            step = model.next(offered, messages, **force)
        except Exception as e:  # noqa: BLE001 - the student never sees this
            kind = _kind(e)
            left = calls.TURN_DEADLINE_S - (time.monotonic() - started)
            if kind in RETRYABLE and not getattr(e, "final", False) and retries < calls.MAX_RETRIES and left > 1:
                retries += 1
                sleep(min(getattr(e, "retry_after", None) or 0.5 * 2 ** retries, max(left - 1, 0)))
                continue
            failed, why = True, f"model_{kind}"
            break
        rounds += 1
        if "tool" in step:
            name, args = step["tool"], step.get("args") or {}
            if name not in offered:
                result = tools.error("not_found", tool=name, offered=offered)
            else:
                result = tools.run(name, args, tc)
            if name == "attach_figure" and "figure" in result:
                # Internal figure metadata is sent to the client only via the local show event.
                result = {"attached": True}
            results.append(result)
            out.calls.append({"name": name, "args": args, "result": result})
            cid = step.get("id") or f"call_{len(out.calls)}"
            messages.append({"role": "assistant", "content": None, "tool_calls": [
                {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]})
            messages.append({"role": "tool", "tool_call_id": cid, "content": json.dumps(result, ensure_ascii=False)})
            if name == "end_roleplay" and result.get("ended"):  # code closes the turn with the fixed line
                closed = result
                break
            continue
        reply = (step.get("text") or "").strip()
        if not reply:
            failed, why = True, "empty_reply"

    if closed:  # ended in words, like the End tap: the asking turn isn't one of the twelve
        session.student_turns -= 1
        session.transcript.pop()
        out.sentences = [roleplay.CLOSE["student"]]
        out.roleplay = {**session.public(), "grade": closed["grade"]}
        out.ms = int((time.monotonic() - started) * 1000)
        return out
    # Check the whole reply before sentence splitting: a number split across sentences
    # must not evade the individual-sentence check or commit staged writes.
    if not failed and reply and _model_phone(reply):
        out.blocked.append({"validator": "phone", "sentence": reply})
        failed, why = True, "validator_phone"
    if failed:
        out.fallback_used = True
        out.sentences = [_fallback_line(lane, page)]
    else:
        # what the model was shown (card, plan, memories, conversation) backs a number too, as tool results do; the
        # rules and persona don't (6 Dec, audit: a number in the rules' own text counted as on the record)
        vctx = {"tool_results": results, "student_text": inp.text, "shown": shown_text(messages, skip=system)}
        if session:  # in role play, numbers may come from the seeded brief or anything said in the session
            vctx["student_text"] = " ".join([brief or "", *(t["text"] for t in session.transcript)])
        backs: list[str] = []  # back-off lines, said once each at the END of the reply (demo contract, invariant 3)
        for s in (x.strip() for x in SENTENCE.split(reply) if x.strip()):
            leaked = bool(LEAK.search(s))
            item_id = page.get("item_id")
            if item_id:
                from prototype.api.professor import leak

                leaked = leaked or bool(leak(s, item_id))
            if _model_phone(s):
                out.blocked.append({"validator": "phone", "sentence": s})
            elif leaked:
                out.blocked.append({"validator": "leak", "sentence": s})
            elif (kept := claims.keep(s, vctx)) != s:
                lines = lambda t: [x for x in t.split("\n") if x.strip()]  # noqa: E731
                if kept:
                    out.sentences.append(kept)  # a list keeps its backed lines
                if len(lines(kept)) < len(lines(s)):  # only a dropped line earns the back-off
                    out.blocked.append({"validator": "claim", "sentence": s})
                    for line in claims.back_offs(s, vctx) or [claims.BACK_OFF]:  # a number or a prerequisite line
                        if line not in backs:
                            backs.append(line)
            else:
                out.sentences.append(s)
        # the back-off lines go at the end: a dropped sentence never gets a line spliced into the middle of an answer,
        # and a lesson gets none (demo: v2-final's claims.keep, the demo's placement)
        if backs and not LESSON.search(reply):
            out.sentences.extend(b for b in backs if b not in out.sentences)
        if any(s not in claims.BACK_OFFS for s in out.sentences):  # G-7: the student saw a reply, so the cost was told
            for g in tc.rehearsed:
                switch.TALKS.record(inp.student_id, g, out.turn_id)
        if not out.sentences:
            out.sentences = [NO_NOTES if lane == "side" else _fallback_line(lane, page)]
        cites, sources = _cites(out.sentences, tc.passages)
        if lane == "side" and not cites:
            out.blocked.append({"validator": "citation", "sentence": "side answer had no note citation"})
            out.sentences = [NO_NOTES]
            cites, sources = [], []
        if (lane == "main" and not rp and not cites and (handed or (withheld and not _searched(out)))
                and _wants_deeper(out, tc, mode, inp.text)):  # a teaching answer only, never a record question
            out.blocked.append({"validator": "citation_main", "sentence": "main answer cited no note"})
            out.deeper = not inp.deep  # kept, never swapped for a canned line; the dock may search deeper
        out.improved = bool(inp.deep and cites)
        staged = list(tc.staged)
        out.writes = ledger.commit(tc.staged)
        out.remembered = remembered(staged, out.writes)
        out.shows = tc.shows
        out.cites, out.sources = cites, sources
    _note(out, why)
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


DEEP_TOOLS = {"search_notes", "recall", "show_cards", "explain_path", "attach_figure"}
ACKS = {"ok", "okay", "k", "thanks", "thank you", "thx", "yes", "no", "yep", "nope", "cool", "great", "hi", "hello", "bye"}
REFERS_BACK = re.compile(r"\b(that|this|it|again|why|simpler|more|another|example|elaborate|explain)\b", re.I)
# words that carry no topic: a follow-up made only of these ("explain that again", "why?") means the last reply's topic
FILLER = {"that", "this", "it", "again", "why", "simpler", "more", "another", "example", "elaborate", "explain", "please",
          "can", "you", "could", "give", "me", "an", "a", "the", "one", "some", "say", "in", "way", "words", "how",
          "what", "do", "does", "is", "mean", "means", "i", "dont", "don't", "get", "understand", "still", "so", "and",
          "with", "of", "to", "simple", "simply", "bit", "little", "detail", "details", "also", "other", "ok", "okay"}
# the student's record, plan and app: answered from context, never a reason to search the notes deeper
RECORD_ASK = re.compile(r"\b(c?gpa|sgpa|cpi|grades?|marks?|credits?|semesters?|streak|points|plan|schedule|today|"
                        r"tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday|week|deadline|exams?|"
                        r"goal|transcript|record|notebook)\b", re.I)
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="plux-presearch")


def presearch_on() -> bool:
    return os.environ.get("PLUX_PRESEARCH", "1").strip().lower() not in ("0", "false", "off", "no")


def presearch_wait() -> float:
    try:
        return float(os.environ.get("PRESEARCH_WAIT_S", "1.2"))  # 04h §4: ground() inside 1.2 s
    except ValueError:
        return 1.2


def _ack(text: str) -> bool:
    return text.strip().lower().strip(".!? ") in ACKS


def _query(text: str, last_reply: str) -> str:
    """The search words: the student's own; a short or referring-back follow-up ("explain that again") also carries
    the start of Plux's last reply, so the search finds the topic the student means."""
    if last_reply and _refers_back(text):
        return f"{text} {last_reply[:200]}"
    return text


def _refers_back(text: str) -> bool:
    """A short follow-up with no topic word of its own: "explain that again" yes, "explain recursion" no."""
    words = re.findall(r"[a-z']+", text.lower())
    return len(words) <= 6 and bool(REFERS_BACK.search(text)) and all(w in FILLER for w in words)


def _wants_deeper(out: TurnOut, tc, mode: str | None, text: str) -> bool:
    """Only a teaching answer is worth a deeper search: not a role play, a record or plan question, a turn that ran
    another tool or staged a write (it acted on the record), or a fallback. A Talk turn may get one (6 Dec, product
    lead's call: voice searches deeper too, with the same wait and Stop as the sidebar)."""
    if mode == "roleplay" or out.fallback_used or tc.staged or RECORD_ASK.search(text):
        return False
    return all(c["name"] == "search_notes" for c in out.calls)


def _presearch(student_id: str, text: str, thread_id: str | None) -> dict:
    """The fast pass (runs in a thread, beside the context build): one embedding and one kb search, as search_notes
    runs them. `vector` False means the notes came from word match (no cosine floor), so they are not handed over."""
    from prototype.api import retrieval_port, vectors

    from . import chat_store

    last = chat_store.last_reply(thread_id) if thread_id and _refers_back(text) else ""
    q = _query(text, last)
    vec, _mode = vectors.message_vector(student_id, q)
    notes = retrieval_port.passages(tools._profile(student_id), q, tools.NOTES_K, qvec=vec if vec else False)
    return {"query": q, "notes": notes, "vector": bool(vec)}


def _hand_over(fast, messages: list[dict], results: list, out: TurnOut, tc) -> tuple[bool, bool]:
    """Join the fast pass (at most presearch_wait()) and hand its notes to the model as a search_notes exchange, the
    same shape the loop writes, so cites, sources and the claim check read them as any search. Returns (handed,
    withheld): withheld means word-match notes existed but had no cosine floor, so the model didn't get them."""
    if fast is None:
        return False, False
    try:
        got = fast.result(timeout=presearch_wait())
    except Exception:  # noqa: BLE001 - slow or failed: the turn goes on without notes; a deeper pass may follow
        return False, True
    notes = got.get("notes") or []
    if not notes:
        return False, False
    if not got.get("vector"):
        return False, True
    for n in notes:
        tc.passages.setdefault(str(n["id"]), n)
    args = {"query": got["query"], "card": None, "where": None}
    result = {"notes": notes, "untrusted": True}
    results.append(result)
    out.calls.append({"name": "search_notes", "args": args, "result": result})
    messages.append({"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_presearch", "type": "function", "function": {"name": "search_notes", "arguments": json.dumps(args)}}]})
    messages.append({"role": "tool", "tool_call_id": "call_presearch", "content": json.dumps(result, ensure_ascii=False)})
    return True, False


def _searched(out: TurnOut) -> bool:
    return any(c["name"] == "search_notes" for c in out.calls)


def _note(out: TurnOut, why: str) -> None:
    """Keep why a turn didn't show the model's own words: a fallback, sentences a validator dropped, or a context that
    couldn't be read. Never fails the turn."""
    reasons = [why or "fallback"] if out.fallback_used else []
    reasons += sorted({f"validator_{b['validator']}" for b in out.blocked})
    if out.context is not None and out.context.get("gathered") is False:
        reasons.append("context_not_gathered")
    _log(list(dict.fromkeys(reasons)))


def _log(reasons: list[str]) -> None:
    if not reasons:
        return
    try:
        from prototype.api.llm import get_llm

        llm = get_llm()
        if llm is not None:
            for r in reasons:
                llm.note_fallback("turn", f"plux:{r}")
    except Exception:  # noqa: BLE001
        pass


def _cites(sentences: list[str], passages: dict[str, dict]) -> tuple[list[str], list[dict]]:
    """T228: the passages the shown reply cites as [id], among this turn's search results, and their page cites."""
    ids: list[str] = []
    for s in sentences:
        ids += [i for i in CITE.findall(s) if i in passages and i not in ids]
    sources: list[dict] = []
    for i in ids:
        sources += [x for x in passages[i].get("sources") or [] if x not in sources]
    return ids, sources


END_WORDS = {"/end", "end", "end it", "stop the role play", "end the role play"}


def _agent_mode(ctx: dict, student_id: str) -> tuple[str | None, Any]:
    """The one agent's add-on for this turn (T201), from state, never from the student's words, and its role-play
    session. A role play the page names (by its kind, or the stored session's) comes first; else any role play the
    student has live, whatever the page says, so no write tool is offered while one runs; else talk on the talk screen
    or with no goal yet. A named role play that is missing or ended gives (roleplay, None): the gate says it ended."""
    page = ctx.get("page") or {}
    named_id = page.get("modality_session")
    named = roleplay.STORE.get(named_id, student_id) if named_id else None
    if named_id and (page.get("kind") in lanes.ROLEPLAY_KINDS or (named and named.kind in lanes.ROLEPLAY_KINDS)):
        return "roleplay", named
    live = roleplay.STORE.live_for(student_id)
    if live:
        return "roleplay", live
    if page.get("screen") == "talk" or lanes.no_goal(ctx):
        return "talk", None
    return None, None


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
