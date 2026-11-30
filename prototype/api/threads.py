"""Threads: the Professor's conversations (Part 2 §2.2, decision PC-02).

A student has one open dock thread, one thread per board (a practice block, keyed by topic) and one per onboarding
draft. A thread closes itself lazily, on the next touch: after CHAT_THREAD_IDLE_HOURS of wall time, or once the
student's simulated clock has moved CHAT_THREAD_IDLE_DAYS past the last turn (the admin time machine then makes a
new session, which is how the demo shows memory across sessions). There is no timer.

Turns live in p1_turns with a `thread_id` and a `kind`: `main` is the thread's line, `aside` a side question or its
answer (the main line never reads them), `note` a line written by code (a lesson event, a saved aside).

Old rows: a `session_id` is not unique across students (the evals post fixed strings), so it is never a thread id.
Old turns are backfilled into closed `dock` threads keyed `legacy:<session_id>`, and a turn that still posts only a
`session_id` lands in that student's open `legacy:` thread.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import Any

from psycopg.types.json import Jsonb

from prototype.api import db

KINDS = ("dock", "board", "onboarding")
NOTE_MAX = 160

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_threads (
  id            text PRIMARY KEY,
  student_id    text NOT NULL,
  kind          text NOT NULL CHECK (kind IN ('dock','board','onboarding')),
  surface_key   text,
  title         text,
  status        text NOT NULL DEFAULT 'open' CHECK (status IN ('open','closed')),
  closed_reason text,
  summary       text NOT NULL DEFAULT '',
  summary_upto  bigint NOT NULL DEFAULT 0,
  summary_n     int NOT NULL DEFAULT 0,
  frozen        jsonb,
  state         jsonb NOT NULL DEFAULT '{}',
  opened_day    double precision,
  last_day      double precision,
  busy_until    timestamptz,
  busy_turn     text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  last_turn_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_threads_one_open
  ON p1_threads (student_id, kind, coalesce(surface_key, '')) WHERE status = 'open';
CREATE INDEX IF NOT EXISTS p1_threads_student ON p1_threads (student_id, last_turn_at DESC);

ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS thread_id text;
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'main';
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS client_turn_id text;
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS tokens int;
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS modality text NOT NULL DEFAULT 'text';
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS page jsonb;
ALTER TABLE p1_turns ADD COLUMN IF NOT EXISTS redacted boolean NOT NULL DEFAULT false;
CREATE INDEX IF NOT EXISTS p1_turns_thread ON p1_turns (thread_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS p1_turns_once
  ON p1_turns (thread_id, client_turn_id, role) WHERE client_turn_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS p1_session_notes (
  id          bigserial PRIMARY KEY,
  student_id  text NOT NULL,
  thread_id   text NOT NULL UNIQUE,
  kind        text NOT NULL,
  surface_key text,
  day         double precision,
  note        text NOT NULL,
  source      text NOT NULL DEFAULT 'llm',
  fts         tsvector GENERATED ALWAYS AS (to_tsvector('simple', note)) STORED,
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_session_notes_fts ON p1_session_notes USING gin (fts);
CREATE INDEX IF NOT EXISTS p1_session_notes_student ON p1_session_notes (student_id, id DESC);

-- backfill: every old (student, session) pair becomes one closed dock thread
WITH legacy AS (
  SELECT DISTINCT student_id, session_id FROM p1_turns WHERE thread_id IS NULL
), made AS (
  INSERT INTO p1_threads (id, student_id, kind, surface_key, status, closed_reason)
  SELECT substr(md5(random()::text || student_id || session_id), 1, 12), student_id, 'dock',
         'legacy:' || session_id, 'closed', 'legacy'
  FROM legacy
  RETURNING id, student_id, surface_key
)
UPDATE p1_turns t SET thread_id = made.id
FROM made
WHERE t.thread_id IS NULL AND t.student_id = made.student_id AND 'legacy:' || t.session_id = made.surface_key;
"""

TABLES = ("p1_threads", "p1_session_notes")

COLS = ("id, student_id, kind, surface_key, title, status, closed_reason, summary, summary_upto, summary_n, frozen, "
        "state, opened_day, last_day, created_at, last_turn_at")


def _float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def idle_hours() -> float:
    return _float("CHAT_THREAD_IDLE_HOURS", 2)  # 04i §2 (30 Nov): a session closes after 2 h idle


def idle_days() -> float:
    return _float("CHAT_THREAD_IDLE_DAYS", 0.5)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def clock(sid: str) -> float:
    """The student's simulated day (World.clock without needing the world)."""
    with db.cursor() as cur:
        cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (sid,))
        r = cur.fetchone()
    return float(r["now_days"]) if r else 0.0


def get(tid: str) -> dict | None:
    with db.cursor() as cur:
        cur.execute(f"SELECT {COLS}, busy_until, busy_turn FROM p1_threads WHERE id=%s", (tid,))
        r = cur.fetchone()
    return dict(r) if r else None


def _open_row(sid: str, kind: str, surface_key: str | None) -> dict | None:
    with db.cursor() as cur:
        cur.execute(f"SELECT {COLS}, (now() - last_turn_at) > make_interval(secs => %s) AS wall_idle "
                    "FROM p1_threads WHERE student_id=%s AND kind=%s AND coalesce(surface_key,'')=%s "
                    "AND status='open'", (idle_hours() * 3600, sid, kind, surface_key or ""))
        r = cur.fetchone()
    return dict(r) if r else None


def idle_reason(row: dict, day: float) -> str | None:
    """Why an open thread should close on this touch, or None. Onboarding threads never idle out."""
    if row["kind"] == "onboarding":
        return None
    if row.get("wall_idle"):
        return "idle"
    if row.get("last_day") is not None and day - float(row["last_day"]) > idle_days():
        return "sim_jump"
    return None


def open_or_resume(sid: str, kind: str = "dock", surface_key: str | None = None, title: str | None = None,
                   day: float | None = None) -> dict:
    """The open thread for (student, kind, surface), closing it first if it has gone idle. Idempotent."""
    if kind not in KINDS:
        raise ValueError(f"unknown thread kind {kind}")
    day = clock(sid) if day is None else day
    row = _open_row(sid, kind, surface_key)
    if row is not None:
        why = idle_reason(row, day)
        if why is None:
            return row
        close(row["id"], why)
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_threads (id, student_id, kind, surface_key, title, opened_day, last_day) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (student_id, kind, coalesce(surface_key, '')) WHERE status = 'open' DO NOTHING",
            (new_id(), sid, kind, surface_key, title, day, day))
    row = _open_row(sid, kind, surface_key)
    assert row is not None
    if kind == "dock" and surface_key is None and row.get("summary_n") == 0 and not row.get("frozen"):
        try:  # Part 4 §4.5: a new session may start with "last time…"
            from prototype.api import nudges

            nudges.session_start(sid, row)
        except Exception:  # noqa: BLE001 - a nudge never blocks a turn
            pass
    return row


class UnknownThread(LookupError):
    """A thread id that doesn't exist or belongs to another student."""


def resolve(sid: str, *, thread_id: str | None = None, session_id: str | None = None, screen: str | None = None,
            topic: str | None = None, title: str | None = None) -> dict:
    """Which thread a turn belongs to (§2.2): the thread named; else a legacy session key; else the board for the
    topic on the practise screen; else the student's open dock thread. A named thread that has closed (or gone idle)
    continues as a new open thread of the same kind and surface. KeyError for another student's thread."""
    if thread_id:
        row = get(thread_id)
        if row is None or row["student_id"] != sid:
            raise UnknownThread(thread_id)
        return open_or_resume(sid, row["kind"], row["surface_key"], row["title"])
    if session_id:
        return open_or_resume(sid, "dock", f"legacy:{session_id[:64]}")
    if screen == "practise" and topic:
        return open_or_resume(sid, "board", topic, title)
    return open_or_resume(sid, "dock", None)


def close(tid: str, reason: str, *, write_note: bool = True) -> bool:
    """Close an open thread and queue its close job (fold the rest, write a session note). False if already closed."""
    from prototype.api import jobs

    with db.cursor() as cur:
        with cur.connection.transaction():
            cur.execute("UPDATE p1_threads SET status='closed', closed_reason=%s, busy_until=NULL, busy_turn=NULL "
                        "WHERE id=%s AND status='open' RETURNING id", (reason, tid))
            done = cur.fetchone() is not None
            if done and write_note:
                jobs.enqueue("thread_close", tid, {"reason": reason}, cur=cur)
    return done


def touch(cur, tid: str, day: float) -> None:
    cur.execute("UPDATE p1_threads SET last_turn_at=now(), last_day=%s WHERE id=%s", (day, tid))


def set_state(tid: str, **state: Any) -> None:
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET state = state || %s WHERE id=%s", (Jsonb(state), tid))


def set_title_if_empty(cur, tid: str, text: str) -> None:
    words = " ".join((text or "").split()[:6])[:80]
    if words:
        cur.execute("UPDATE p1_threads SET title=%s WHERE id=%s AND (title IS NULL OR title='')", (words, tid))


# ---------------- the turn lock ----------------

CLAIM_SECONDS = 120


def claim(tid: str, turn_key: str, wait_s: float = 10.0, step_s: float = 0.25) -> bool:
    """One main turn at a time per thread, without holding a transaction through the model call. The claim expires
    after 120 s, so a thread whose process died is freed."""
    deadline = time.monotonic() + wait_s
    while True:
        with db.cursor() as cur:
            cur.execute("UPDATE p1_threads SET busy_until = now() + make_interval(secs => %s), busy_turn=%s "
                        "WHERE id=%s AND (busy_until IS NULL OR busy_until < now()) RETURNING id",
                        (CLAIM_SECONDS, turn_key, tid))
            if cur.fetchone():
                return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(step_s)


def release(cur, tid: str) -> None:
    cur.execute("UPDATE p1_threads SET busy_until=NULL, busy_turn=NULL WHERE id=%s", (tid,))


# ---------------- notes, listing, reading ----------------

def note(tid: str, text: str, sid: str | None = None, cur=None, limit: int = NOTE_MAX) -> int | None:
    """A line written by code, never by a person or the model. Capped at 160 characters (a saved side question
    keeps its answer's first 300)."""
    text = " ".join((text or "").split())[:limit]
    if not text:
        return None

    def run(c) -> int:
        nonlocal sid
        if sid is None:
            c.execute("SELECT student_id FROM p1_threads WHERE id=%s", (tid,))
            r = c.fetchone()
            sid = r["student_id"] if r else ""
        c.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id, kind, tokens) "
                  "VALUES (%s,%s,'code',%s,%s,'note',%s) RETURNING id",
                  (sid, tid, text, tid, (len(text) + 3) // 4))
        nid = int(c.fetchone()["id"])
        c.execute("UPDATE p1_threads SET last_turn_at=now() WHERE id=%s", (tid,))
        return nid

    if cur is not None:
        return run(cur)
    with db.cursor() as c:
        return run(c)


def list_threads(sid: str, kind: str | None = None, status: str | None = None, limit: int = 20) -> list[dict]:
    q = ["t.student_id=%s"]
    args: list[Any] = [sid]
    if kind:
        q.append("t.kind=%s")
        args.append(kind)
    if status:
        q.append("t.status=%s")
        args.append(status)
    args.append(max(1, min(limit, 100)))
    with db.cursor() as cur:
        cur.execute(
            "SELECT t.id, t.kind, t.surface_key, t.title, t.status, t.last_turn_at, t.summary <> '' AS has_summary, "
            "(SELECT count(*) FROM p1_turns u WHERE u.thread_id=t.id) AS turns "
            f"FROM p1_threads t WHERE {' AND '.join(q)} ORDER BY t.last_turn_at DESC, t.id LIMIT %s", args)
        return [dict(r) for r in cur.fetchall()]


TURN_COLS = ("id, role, text, intent, source, reply, kind, page, modality, redacted, client_turn_id, created_at, "
             "latency_ms")


def turns(tid: str, before: int | None = None, limit: int = 40, asides: bool = True) -> list[dict]:
    """The thread's turns, newest last. Redacted turns still show to the student (their own words)."""
    q = ["thread_id=%s"]
    args: list[Any] = [tid]
    if before:
        q.append("id < %s")
        args.append(before)
    if not asides:
        q.append("kind <> 'aside'")
    args.append(max(1, min(limit, 200)))
    with db.cursor() as cur:
        cur.execute(f"SELECT {TURN_COLS} FROM p1_turns WHERE {' AND '.join(q)} ORDER BY id DESC LIMIT %s", args)
        return list(reversed([dict(r) for r in cur.fetchall()]))


def view(tid: str, before: int | None = None, limit: int = 40, asides: bool = True) -> dict:
    row = get(tid)
    if row is None:
        raise KeyError(tid)
    row.pop("busy_turn", None)
    return {**row, "turns": turns(tid, before, limit, asides)}


def last_session_notes(sid: str, kind: str = "dock", surface_key: str | None = None, n: int = 2) -> list[dict]:
    """For a new thread: the last notes. A board puts the last note for the same card first, then the latest dock note."""
    with db.cursor() as cur:
        out: list[dict] = []
        if kind == "board" and surface_key:
            cur.execute("SELECT id, kind, surface_key, day, note FROM p1_session_notes WHERE student_id=%s "
                        "AND kind='board' AND surface_key=%s ORDER BY id DESC LIMIT 1", (sid, surface_key))
            out += [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT id, kind, surface_key, day, note FROM p1_session_notes WHERE student_id=%s "
                    "ORDER BY id DESC LIMIT %s", (sid, n + len(out)))
        for r in cur.fetchall():
            if len(out) >= n:
                break
            if all(r["id"] != o["id"] for o in out):
                out.append(dict(r))
    return out[:n]
