"""Part 4 P0: capture behaviour as an append-only event log (rule 1: events are a log; replay gives the same state).

Hot files only call `record(...)`. It never raises, so capture can't break an answer. `fold(events)` is pure: the
same log gives the same state, which is what the P0 check replays. A test-session tag (a teammate sitting with a
student) lives only in `p1_sessions.test_tag`: display name, never in an event, never sent to Langfuse."""

from __future__ import annotations

import logging
import statistics
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from prototype.api import db

log = logging.getLogger("funda.behaviour")
router = APIRouter(prefix="/api/students", tags=["behaviour"])

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_events (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  session_id text,
  t_days double precision NOT NULL DEFAULT 0,
  kind text NOT NULL,             -- answer_given | hint_given | session_started | session_ended
  data jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_events_student ON p1_events (student_id, id);
CREATE TABLE IF NOT EXISTS p1_sessions (
  id text PRIMARY KEY,
  student_id text NOT NULL,
  planned_minutes double precision,
  test_tag text,                  -- display name of the teammate sitting in; Postgres only
  started_at timestamptz NOT NULL DEFAULT now(),
  ended_at timestamptz
);
ALTER TABLE p1_sessions ADD COLUMN IF NOT EXISTS thread_id text;  -- Part 2: the board thread this block opened
"""
TABLES = ("p1_events", "p1_sessions")
KINDS = ("answer_given", "hint_given", "session_started", "session_ended")


def record(student_id: str | None, kind: str, session: str | None = None, **data: Any) -> int | None:
    """Append one event. Never raises. Returns the event id."""
    if not student_id or kind not in KINDS:
        return None
    try:
        from psycopg.types.json import Jsonb

        with db.cursor() as cur:
            cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (student_id,))
            row = cur.fetchone()
            t = float(row["now_days"]) if row else 0.0
            cur.execute("INSERT INTO p1_events (student_id, session_id, t_days, kind, data) "
                        "VALUES (%s,%s,%s,%s,%s) RETURNING id",
                        (student_id, session[:64] if session else None, t, kind, Jsonb(data)))
            eid = cur.fetchone()["id"]
    except Exception as e:  # noqa: BLE001
        log.warning("behaviour.record failed: %s", type(e).__name__)
        return None
    board_note(student_id, kind, session, data)
    return eid


# ---------------- Part 2 §2.2: a practice block is a board thread; its events become short notes ----------------

def _board_of(session: str | None) -> str | None:
    if not session:
        return None
    with db.cursor() as cur:
        cur.execute("SELECT thread_id FROM p1_sessions WHERE id=%s", (session[:64],))
        r = cur.fetchone()
    return r["thread_id"] if r else None


def note_text(kind: str, data: dict, n: int, right: int) -> str | None:
    """One line from a fixed template per event kind. Never the answer text, never the answer key."""
    if kind == "session_started":
        mins = data.get("planned_minutes")
        return f"Practice block started{f', about {round(mins)} minutes planned' if mins else ''}"
    if kind == "answer_given":
        if data.get("dont_know"):
            return f"Question {n}: said they don't know yet"
        if data.get("shown"):
            return f"Question {n}: answer shown"
        hints = int(data.get("hints") or 0)
        how = "right" if data.get("correct") else "not right"
        return f"Question {n}: {how} on the first try" + (f", after {hints} hint{'s' if hints != 1 else ''}"
                                                           if hints else "")
    if kind == "hint_given":
        return f"Hint {int(data.get('rung') or 1)} shown"
    if kind == "session_ended":
        return f"Block finished: {right} of {n} right" if n else "Block closed"
    return None


def board_note(student_id: str, kind: str, session: str | None, data: dict) -> None:
    """Write the event as a note on its board thread, and keep the board's position for a side question's way back.
    `session_ended` closes the board thread (reason lesson_done). Never raises."""
    try:
        from prototype.api import threads

        tid = _board_of(session)
        if not tid:
            return
        with db.cursor() as cur:
            cur.execute("SELECT count(*) FILTER (WHERE kind='answer_given') AS n, "
                        "count(*) FILTER (WHERE kind='answer_given' AND (data->>'correct')::boolean) AS right "
                        "FROM p1_events WHERE session_id=%s AND student_id=%s", (session[:64], student_id))
            c = cur.fetchone()
        n, right = int(c["n"]), int(c["right"])
        text = note_text(kind, data, n, right)
        if text:
            threads.note(tid, text, student_id)
        if kind == "answer_given":
            of = int(data.get("of") or 0)
            threads.set_state(tid, step={"n": n + 1, "of": of if of > n else None})
        if kind == "session_ended":
            threads.close(tid, "lesson_done")
    except Exception as e:  # noqa: BLE001
        log.warning("behaviour.board_note failed: %s", type(e).__name__)


def events(student_id: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, session_id, t_days, kind, data FROM p1_events WHERE student_id=%s ORDER BY id",
                    (student_id,))
        return list(cur.fetchall())


def fold(evs: list[dict]) -> dict:
    """Pure replay: the same events in the same order always give the same dict."""
    secs: list[float] = []
    per_item: dict = {}
    n = hints = dont_know = shown = attempts = 0
    sessions: list[str] = []
    for e in evs:
        d = e["data"] or {}
        if e["kind"] == "answer_given":
            n += 1
            hints += int(d.get("hints") or 0)
            attempts += int(d.get("attempts") or 1)
            dont_know += bool(d.get("dont_know"))
            shown += bool(d.get("shown"))
            if d.get("seconds"):
                secs.append(float(d["seconds"]))
            it = per_item.setdefault(d.get("item"), {"answers": 0, "seconds": 0.0, "hints": 0})
            it["answers"] += 1
            it["seconds"] += float(d.get("seconds") or 0)
            it["hints"] += int(d.get("hints") or 0)
        elif e["kind"] == "session_started" and e["session_id"] and e["session_id"] not in sessions:
            sessions.append(e["session_id"])
    return {"answers": n, "attempts": attempts, "hints": hints, "dont_know": dont_know, "shown": shown,
            "seconds_total": round(sum(secs), 3),
            "seconds_median": round(statistics.median(secs), 3) if secs else None,
            "sessions": len(sessions), "items": per_item}


def replay(student_id: str) -> dict:
    return fold(events(student_id))


class SessionIn(BaseModel):
    session: str = Field(min_length=4, max_length=64)
    planned_minutes: float | None = Field(None, ge=0, le=600)
    test_tag: str | None = Field(None, max_length=60)  # teammate's display name; never a roll number
    ended: bool = False
    topic: str | None = Field(None, max_length=120)  # Part 2: the block's topic opens (or resumes) its board thread


@router.post("/{sid}/sessions")
def session(sid: str, body: SessionIn) -> dict:
    """The web app opens (and closes) a session. A test tag marks one a teammate sat in on. With a topic, the
    session opens (or resumes) the board thread for it; the reply carries its id."""
    thread_id = None
    if body.topic and not body.ended:
        from prototype.api import threads
        from prototype.api.engine import world

        if body.topic in world().kg.micro:
            from prototype.api.explain import topic_name

            thread_id = threads.open_or_resume(sid, "board", body.topic, topic_name(body.topic))["id"]
    with db.cursor() as cur:
        if body.ended:
            cur.execute("UPDATE p1_sessions SET ended_at=now() WHERE id=%s AND student_id=%s", (body.session, sid))
        else:
            cur.execute("INSERT INTO p1_sessions (id, student_id, planned_minutes, test_tag) VALUES (%s,%s,%s,%s) "
                        "ON CONFLICT (id) DO UPDATE SET test_tag=COALESCE(EXCLUDED.test_tag, p1_sessions.test_tag)",
                        (body.session, sid, body.planned_minutes, (body.test_tag or "").strip() or None))
            if thread_id:
                cur.execute("UPDATE p1_sessions SET thread_id=%s WHERE id=%s AND student_id=%s",
                            (thread_id, body.session, sid))
    record(sid, "session_ended" if body.ended else "session_started", body.session,
           planned_minutes=body.planned_minutes, tagged=bool(body.test_tag))
    return {"ok": True, "thread_id": thread_id}
