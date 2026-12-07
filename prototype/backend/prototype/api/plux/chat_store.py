"""Plux's conversation memory (6 Dec): a finished turn is written to the student's own thread in `p1_turns`, the table
the Professor's chats use, so the next turn's context reads it back (history, rolling summary, session notes, recalled
chat) and compaction, Forget and the thread views already cover it.

What is stored: the student's text and Plux's reply with its cites, on the open dock thread (or the thread the client
names). What is not: an off-the-record turn (never reaches this module), a guard line, a fallback line, a role play."""
from __future__ import annotations

import json

from psycopg.types.json import Jsonb

from prototype.api import context, db, jobs, threads


def thread_for(sid: str, thread_id: str | None) -> dict | None:
    """The thread a turn belongs to: the one named, else the student's open dock thread. None when the records can't
    be read (the turn goes on without memory)."""
    try:
        try:
            return threads.resolve(sid, thread_id=thread_id)
        except threads.UnknownThread:  # a stale or foreign id: the open dock thread
            return threads.resolve(sid)
    except Exception:  # noqa: BLE001 - memory is a nicety; the turn never fails for it
        return None


def recent_lines(thread: dict | None, n: int = 6) -> list[str]:
    """The thread's last `n` turns as "Student: ..." / "You: ..." lines, for the paths that don't build the agent's full
    context (a /btw side question). Empty when there is no thread or it can't be read."""
    if not thread:
        return []
    try:
        rows = context.unsummarised(thread)[-n:]
    except Exception:  # noqa: BLE001 - history is a nicety here too
        return []
    return [f"{'Student' if r['role'] == 'student' else 'You'}: {r['text']}" for r in rows if r.get("text")]



def last_reply(thread_id: str) -> str:
    """Plux's last main reply on the thread, for a follow-up's search words. Empty when there is none or it can't be
    read."""
    try:
        with db.cursor() as cur:
            cur.execute("SELECT text FROM p1_turns WHERE thread_id=%s AND role='professor' AND kind='main' "
                        "AND NOT redacted ORDER BY id DESC LIMIT 1", (thread_id,))
            row = cur.fetchone()
        return str(row["text"] or "") if row else ""
    except Exception:  # noqa: BLE001
        return ""


def revise(tid: str, turn_id: str, reply: str, *, cites: list[str], sources: list[dict]) -> bool:
    """The deeper pass found a cited answer: it replaces Plux's stored reply for that turn, so the thread and the next
    turn's context read the better one. True when a row changed. Never raises."""
    detail = {"kind": "words", "cites": cites, "sources": sources, "revised": True}
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE p1_turns SET text=%s, reply=%s, tokens=%s WHERE thread_id=%s AND client_turn_id=%s "
                        "AND role='professor'", (reply, json.dumps(detail, default=str), context.tokens(reply), tid,
                                                  turn_id))
            return bool(cur.rowcount)
    except Exception:  # noqa: BLE001
        return False


def cut_to_heard(sid: str, turn_id: str, upto: int) -> bool:
    """Barge-in (R-102): the student talked over Plux after `upto` spoken lines, so the stored reply becomes the lines
    they heard (the say refs `turn:p<turn_id>:1..upto`, stored by the voiced turn) and the next turn's context reads
    only those. True when a row changed. Never raises."""
    try:
        with db.cursor() as cur:
            cur.execute("SELECT ref, say FROM p1_spoken WHERE student_id=%s AND ref = ANY(%s)",
                        (sid, [f"turn:p{turn_id}:{i}" for i in range(1, upto + 1)]))
            rows = cur.fetchall()
            if not rows and upto:
                return False
            said = sorted(((r["ref"], r["say"]) if isinstance(r, dict) else (r[0], r[1]) for r in rows),
                          key=lambda x: int(x[0].rsplit(":", 1)[1]))
            heard = " ".join(say for _, say in said)
            cur.execute("UPDATE p1_turns SET text=%s, tokens=%s, reply = coalesce(reply, '{}'::jsonb) || %s::jsonb "
                        "WHERE student_id=%s AND client_turn_id=%s AND role='professor'",
                        (heard + " [cut off]" if heard else "[cut off before speaking]", context.tokens(heard),
                         json.dumps({"spoken_upto": upto, "cut": True}), sid, turn_id))
            return bool(cur.rowcount)
    except Exception:  # noqa: BLE001
        return False


def record(sid: str, tid: str, turn_id: str, text: str, reply: str, *, cites: list[str], sources: list[dict],
           page: dict, ms: int) -> None:
    """Write the student's turn and Plux's reply in one transaction, move the thread's clock and queue compaction when
    it may be due. A repeated `turn_id` writes nothing twice. Never raises."""
    detail = {"kind": "words", "cites": cites, "sources": sources}
    pg = Jsonb(page) if page else None
    try:
        with db.cursor() as cur:
            with cur.connection.transaction():
                cur.execute(
                    "INSERT INTO p1_turns (student_id, session_id, role, text, intent, source, thread_id, kind, "
                    "client_turn_id, tokens, page) VALUES (%s,%s,'student',%s,'plux','llm',%s,'main',%s,%s,%s) "
                    "ON CONFLICT (thread_id, client_turn_id, role) WHERE client_turn_id IS NOT NULL DO NOTHING",
                    (sid, tid, text, tid, turn_id, context.tokens(text), pg))
                cur.execute(
                    "INSERT INTO p1_turns (student_id, session_id, role, text, intent, source, reply, latency_ms, "
                    "thread_id, kind, client_turn_id, tokens, page) "
                    "VALUES (%s,%s,'professor',%s,'plux','llm',%s,%s,%s,'main',%s,%s,%s) "
                    "ON CONFLICT (thread_id, client_turn_id, role) WHERE client_turn_id IS NOT NULL DO NOTHING",
                    (sid, tid, reply, json.dumps(detail, default=str), ms, tid, turn_id, context.tokens(reply), pg))
                threads.touch(cur, tid, threads.clock(sid))
                threads.set_title_if_empty(cur, tid, text)
                if context.needs_fold(cur, tid):
                    jobs.enqueue("compact", tid, cur=cur)
    except Exception:  # noqa: BLE001
        pass
