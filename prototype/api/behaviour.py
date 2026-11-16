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
            return cur.fetchone()["id"]
    except Exception as e:  # noqa: BLE001
        log.warning("behaviour.record failed: %s", type(e).__name__)
        return None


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


@router.post("/{sid}/sessions")
def session(sid: str, body: SessionIn) -> dict:
    """The web app opens (and closes) a session. A test tag marks one a teammate sat in on."""
    with db.cursor() as cur:
        if body.ended:
            cur.execute("UPDATE p1_sessions SET ended_at=now() WHERE id=%s AND student_id=%s", (body.session, sid))
        else:
            cur.execute("INSERT INTO p1_sessions (id, student_id, planned_minutes, test_tag) VALUES (%s,%s,%s,%s) "
                        "ON CONFLICT (id) DO UPDATE SET test_tag=COALESCE(EXCLUDED.test_tag, p1_sessions.test_tag)",
                        (body.session, sid, body.planned_minutes, (body.test_tag or "").strip() or None))
    record(sid, "session_ended" if body.ended else "session_started", body.session,
           planned_minutes=body.planned_minutes, tagged=bool(body.test_tag))
    return {"ok": True}
