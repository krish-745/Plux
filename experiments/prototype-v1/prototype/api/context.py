"""Conversation memory for the Professor, ported from 6.1-integration `professor/context.py` (agreed 2026-11-14).

What the model sees each turn, besides the facts its handler computed:
1. The profile (the student card) and the memory INDEX, one line per memory (`memory.index`).
2. The running summary of older turns (compaction), one per student, kept across sessions.
3. Recent turns word for word: as many of the newest as fit in CHAT_RECENT_TOKENS (default 3,000), never fewer than
   CHAT_RECENT_MIN_TURNS (default 4). Both are settings, to be tuned by evals rather than guessed.
4. Compaction: once the turns not yet summarized pass CHAT_SUMMARY_TRIGGER tokens (default 6,000), the oldest ones
   outside the recent window fold into the running summary (one cheap model call through the door, effort `low`;
   code writes a plain summary if the model is down). Every turn stays in p1_turns; only what the model sees shrinks.

6.1's fixed SYSTEM prompt and the agent's message builder are not ported: the prototype keeps its own router and
handlers, and passes this context inside the facts JSON. Tokens are estimated as characters / 4.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

from prototype.api import db
from prototype.api import memory as mem


def setting(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def tokens(text: str) -> int:
    return (len(text or "") + 3) // 4


def recent_window(turns: list[dict[str, Any]], budget: int | None = None, min_turns: int | None = None) -> int:
    """How many of the newest turns to keep word for word: as many as fit in the budget, at least min_turns."""
    budget = setting("CHAT_RECENT_TOKENS", 3000) if budget is None else budget
    min_turns = setting("CHAT_RECENT_MIN_TURNS", 4) if min_turns is None else min_turns
    used, n = 0, 0
    for t in reversed(turns):
        cost = tokens(t["text"])
        if n >= min_turns and used + cost > budget:
            break
        used += cost
        n += 1
    return n


SUMMARY_SYSTEM = ("Summarize this part of a chat between a student and Funda's Professor for the Professor to read "
                  "later. Keep what matters for guiding them: what they asked for, what they said about themselves, "
                  "checks taken and how they went, plans given, open questions. Under 200 words. Facts only, no "
                  "names, roll numbers or grades.")


def summary_by_code(previous: str, turns: list[dict[str, Any]]) -> str:
    """A plain summary when the model can't write one: the previous summary plus one short line per turn."""
    lines = [previous] if previous else []
    for t in turns:
        who = "Student" if t["role"] == "student" else "Professor"
        kind = t.get("intent")
        text = " ".join((t["text"] or "").split())
        lines.append(f"{who}{f' ({kind})' if kind else ''}: {text[:160]}{'…' if len(text) > 160 else ''}")
    return "\n".join(lines)[-4000:]


def scrub(text: str) -> str:
    """The summary never keeps what memory refuses (contact details, roll numbers, grades, secrets)."""
    out = text
    for pattern, what in mem.BLOCKED:
        out = pattern.sub(f"[{what} removed]", out)
    return out


# ---------------- storage ----------------

def conversation(sid: str) -> dict[str, Any]:
    """Every turn of this student (oldest first) and their running summary."""
    with db.cursor() as cur:
        cur.execute("SELECT summary, summary_upto FROM p1_conversation WHERE student_id=%s", (sid,))
        row = cur.fetchone() or {"summary": "", "summary_upto": 0}
        cur.execute("SELECT id, role, text, intent FROM p1_turns WHERE student_id=%s AND id > %s ORDER BY id",
                    (sid, row["summary_upto"]))
        turns = [dict(r) for r in cur.fetchall()]
    return {"student_id": sid, "summary": row["summary"], "summary_upto": row["summary_upto"], "turns": turns}


def set_summary(sid: str, summary: str, upto: int) -> None:
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_conversation (student_id, summary, summary_upto) VALUES (%s,%s,%s) "
            "ON CONFLICT (student_id) DO UPDATE SET summary=EXCLUDED.summary, summary_upto=EXCLUDED.summary_upto, "
            "updated_at=now()", (sid, summary, upto))


# ---------------- compaction ----------------

def compact(llm: Any, conv: dict[str, Any]) -> dict[str, Any] | None:
    """Fold the oldest unsummarized turns into the running summary when they pass the trigger. Returns what it did.
    `llm` is the prototype's P1LLM (or None: code writes the summary)."""
    trigger = setting("CHAT_SUMMARY_TRIGGER", 6000)
    pending = conv["turns"]
    total = sum(tokens(t["text"]) for t in pending)
    if total <= trigger:
        return None
    keep = recent_window(pending)
    fold = pending[: len(pending) - keep]
    if not fold:
        return None
    t0 = time.perf_counter()
    previous = conv.get("summary") or ""
    body = json.dumps({"summary_so_far": previous,
                       "turns": [{"who": t["role"], "text": t["text"][:1500]} for t in fold]}, ensure_ascii=False)
    summary, by = "", "code"
    if llm is not None:
        r = llm.call_text("chat_summarize", system=SUMMARY_SYSTEM, user=body)
        if r.ok and not r.fake and r.text.strip() and r.finish_reason != "length":
            summary, by = r.text.strip(), "model"
        else:
            llm.note_fallback("chat_summarize", "empty" if r.ok else (r.error or "error").split(":")[0])
    if not summary:
        summary = summary_by_code(previous, fold)
    summary = scrub(summary)
    set_summary(conv["student_id"], summary, fold[-1]["id"])
    conv["summary"], conv["summary_upto"] = summary, fold[-1]["id"]
    conv["turns"] = pending[len(fold):]
    return {"folded_turns": len(fold), "tokens_before": total, "kept_turns": keep, "by": by,
            "summary_chars": len(summary), "ms": round((time.perf_counter() - t0) * 1000, 1)}


def for_model(sid: str, llm: Any = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """The conversation part of the turn's context: the memory index, the running summary and the recent turns
    word for word (compacting first if needed), plus a description of what went in (for the trace)."""
    conv = conversation(sid)
    did = compact(llm, conv)
    history = conv["turns"]
    keep = recent_window(history)
    recent = history[len(history) - keep:] if keep else []
    memories = mem_rows(sid)
    ctx = {
        "memory_index": mem.index(memories),
        "earlier_conversation_summary": conv["summary"] or "(none: the whole conversation is below)",
        "recent_turns": [{"role": t["role"], "text": t["text"]} for t in recent],
    }
    about = {"memories": len(memories), "summary_chars": len(conv["summary"] or ""), "recent_turns": len(recent),
             "recent_tokens": sum(tokens(t["text"]) for t in recent), "unsummarized_turns": len(history),
             "compacted": did}
    return ctx, about


def mem_rows(sid: str) -> list[dict[str, Any]]:
    with db.cursor() as cur:
        cur.execute("SELECT id, type, name, description, body, source, updated_at FROM p1_memory "
                    "WHERE student_id=%s ORDER BY updated_at DESC, id DESC", (sid,))
        return [dict(r) for r in cur.fetchall()]
