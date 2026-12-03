"""When the Professor speaks first (Part 4 §4.5, decision PC-14). Code decides when; a template words it; it arrives as
a chip on the dock button and one line on the desk, and never interrupts.

Moments (PROF-11):
- session_start  a new dock thread opens and a note from an earlier session exists          1 per session
- evidence       first try right after misses on the topic; the struggle trigger (T2 / D017)  1 per check
- plan_change    a new plan version since the last one shown                               1 per session, grouped
- checkpoint     not built: the engine has no checkpoints yet
At most 3 per session; two dismissals stop them for the rest of the session. Wording passes GUILT_WORDS. Templates
only, so no page load ever waits on a model (NFR-01).
"""

from __future__ import annotations

import logging

from psycopg.types.json import Jsonb

from prototype.api import db

log = logging.getLogger("funda.nudges")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_nudges (
  id         bigserial PRIMARY KEY,
  student_id text NOT NULL,
  thread_id  text,                 -- the dock session it belongs to
  moment     text NOT NULL,        -- session_start | evidence | plan_change | checkpoint | followup (T155)
  cause      jsonb NOT NULL,
  text       text NOT NULL,
  source     text NOT NULL DEFAULT 'template',
  status     text NOT NULL DEFAULT 'ready',   -- ready | shown | opened | dismissed | expired
  day        double precision,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_nudges_student ON p1_nudges (student_id, status);
"""
TABLES = ("p1_nudges",)
PER_SESSION, DISMISSALS_STOP = 3, 2


def _session(sid: str) -> str | None:
    with db.cursor() as cur:
        cur.execute("SELECT id FROM p1_threads WHERE student_id=%s AND kind='dock' AND status='open' "
                    "AND (surface_key IS NULL) ORDER BY created_at DESC LIMIT 1", (sid,))
        r = cur.fetchone()
    return r["id"] if r else None


def _clean(text: str) -> str | None:
    from prototype.api.strength import GUILT_WORDS

    low = text.lower()
    return None if any(g in low for g in GUILT_WORDS) else text


def _raise(sid: str, moment: str, cause: dict, text: str, thread_id: str | None = None,
           once_per_session: bool = False) -> dict | None:
    if "~" in sid:
        return None
    text = _clean(text or "")
    if not text:
        return None
    tid = thread_id or _session(sid)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) FILTER (WHERE moment=%s) AS same, count(*) AS n, "
                    "count(*) FILTER (WHERE status='dismissed') AS dismissed FROM p1_nudges "
                    "WHERE student_id=%s AND thread_id IS NOT DISTINCT FROM %s", (moment, sid, tid))
        c = cur.fetchone()
        if c["n"] >= PER_SESSION or c["dismissed"] >= DISMISSALS_STOP or (once_per_session and c["same"]):
            return None
        cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (sid,))
        d = cur.fetchone()
        cur.execute("INSERT INTO p1_nudges (student_id, thread_id, moment, cause, text, day) VALUES (%s,%s,%s,%s,%s,%s) "
                    "RETURNING id, moment, text, status", (sid, tid, moment, Jsonb(cause), text,
                                                           float(d["now_days"]) if d else 0.0))
        return dict(cur.fetchone())


def session_start(sid: str, thread: dict) -> dict | None:
    """A new dock thread opened: if a note from an earlier session exists, offer to pick up there."""
    from prototype.api import threads
    from prototype.api.config import continuity_enabled

    if continuity_enabled():  # T155 (phase L): a check-in the student agreed to, on its day
        from prototype.api import continuity

        continuity.fire_due(sid, thread["id"])
    notes = threads.last_session_notes(sid, "dock", None, 1)
    if not notes:
        return None
    first = next((ln for ln in notes[0]["note"].split("\n") if ln.strip()), "")
    first = first.split(": ", 1)[-1].strip().rstrip(".")
    if not first:
        return None
    return _raise(sid, "session_start", {"note_id": notes[0]["id"]},
                  f"Last time: {first[:100]}. Pick up there?", thread["id"], once_per_session=True)


def on_answers(sid: str, topic: str, graded: list[dict], out: dict) -> list[dict]:
    """After a block: first try right after earlier misses on this topic, or the struggle trigger. Raised when the
    block is done, never while a question is open."""
    from prototype.api.explain import topic_name

    made = []
    trig = out.get("triggers") or []
    if any(str(x).startswith("T2") for x in trig):
        n = _raise(sid, "evidence", {"topic": topic, "trigger": "T2"},
                   f"{topic_name(topic)} is taking a few tries. There's a shorter step for it in your week now.")
        made += [n] if n else []
    elif any(g.get("correct") and int(g.get("attempts") or 1) == 1 for g in graded):
        with db.cursor() as cur:
            cur.execute("SELECT count(*) AS misses FROM p1_events WHERE student_id=%s AND kind='answer_given' "
                        "AND (data->>'correct') = 'false' AND data->>'item' LIKE %s", (sid, f"%{topic}%"))
            misses = int(cur.fetchone()["misses"])
        if misses:
            n = _raise(sid, "evidence", {"topic": topic, "first_try_after_misses": misses},
                       f"First try on {topic_name(topic)}, no hint. That one's yours.")
            made += [n] if n else []
    if out.get("changed"):
        n = plan_change(sid)
        made += [n] if n else []
    return made


def plan_change(sid: str) -> dict | None:
    """One per session, grouping every version since the last plan-change nudge."""
    with db.cursor() as cur:
        cur.execute("SELECT coalesce(max((cause->>'to')::int), 0) AS v FROM p1_nudges WHERE student_id=%s "
                    "AND moment='plan_change'", (sid,))
        last = int(cur.fetchone()["v"])
    from prototype.api.engine import world

    v = world().latest(sid)[0]
    if v <= last:
        return None
    n = v - max(last, v - 99)
    text = "Your plan changed. See what moved and why?" if n == 1 else \
        f"Your plan changed {n} times since you last looked. See what moved and why?"
    return _raise(sid, "plan_change", {"from": last, "to": v}, text, once_per_session=True)


def ready(sid: str) -> list[dict]:
    """The chips for this session, oldest first; reading them marks them shown."""
    tid = _session(sid)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_nudges SET status='expired' WHERE student_id=%s AND status IN ('ready','shown') "
                    "AND thread_id IS DISTINCT FROM %s", (sid, tid))
        cur.execute("UPDATE p1_nudges SET status='shown' WHERE student_id=%s AND status='ready' "
                    "AND thread_id IS NOT DISTINCT FROM %s", (sid, tid))
        cur.execute("SELECT id, moment, text, status, created_at FROM p1_nudges WHERE student_id=%s "
                    "AND thread_id IS NOT DISTINCT FROM %s AND status IN ('ready','shown') ORDER BY id", (sid, tid))
        return [dict(r) for r in cur.fetchall()]


def mark(sid: str, nid: int, status: str) -> bool:
    if status not in ("opened", "dismissed"):
        return False
    with db.cursor() as cur:
        cur.execute("UPDATE p1_nudges SET status=%s WHERE id=%s AND student_id=%s RETURNING id", (status, nid, sid))
        return cur.fetchone() is not None
