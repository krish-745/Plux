"""Continuity (T155, phase L, D022): memory horizons, consented follow-ups and the weekly arc. Behind CONTINUITY_L, off
by default: with it off nothing here changes a turn, a recall or a page (the removal hooks in forget.py are the one
exception, and they only delete: see purge).

1. Horizons (03f section 3). Every memory saved with the flag on carries one of four:
     turn     held for the one message; never stored
     session  lives while the conversation it was said in is open
     14d      lives 14 simulated days
     long     lives until the student removes it (a dated goal still ends on its day)
   The end is `expires_day` (the simulated clock, as tidy() already uses), not a wall-clock time. A row past its end is
   left out of recall at read time (`filter_alive`), and tidy() then marks it expired.
2. Follow-ups. A dated check-in exists only because the student said yes to Plux's offer. It stores the id of that
   yes (a real, unredacted student turn) and is checked again on the day: no consent on file, no nudge. It fires once.
   The student can cancel it; Forget and Forget everything delete it and the nudge it made.
3. The weekly arc. Code only, no model call: counts from the student's own events plus the descriptions of the memories
   they hold, for the last 7 simulated days. Forget deletes the arc, and the next rebuild reads what is left.

The strings the student sees are all in TEXT, so the frontend owner can change them in one place.
"""

from __future__ import annotations

import logging
import re

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from prototype.api import db
from prototype.api import memory as mem
from prototype.api.config import continuity_enabled as enabled  # noqa: F401  (the one switch; read on every call)

log = logging.getLogger("funda.continuity")
router = APIRouter(tags=["continuity"])

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_followups (
  id              bigserial PRIMARY KEY,
  student_id      text NOT NULL,
  topic           text NOT NULL,
  text            text NOT NULL,
  due_day         double precision NOT NULL,
  consent_turn_id bigint NOT NULL,          -- the student's own "yes", checked again on the day
  thread_id       text,
  memory_id       bigint,                    -- the memory it is about, if any: Forget of that memory removes this
  status          text NOT NULL DEFAULT 'pending',   -- pending | fired | cancelled
  nudge_id        bigint,
  created_day     double precision,
  picked_up_at    timestamptz,
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_followups_student ON p1_followups (student_id, status);
CREATE TABLE IF NOT EXISTS p1_weekly_arc (
  id           bigserial PRIMARY KEY,
  student_id   text NOT NULL,
  week_end_day integer NOT NULL,
  arc          jsonb NOT NULL,
  built_day    double precision,
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (student_id, week_end_day)
);
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS horizon text;   -- NULL = a row from before the flag: long
"""
TABLES = ("p1_followups", "p1_weekly_arc")

# Everything a student reads from this feature. Plain, short, never about health.
TEXT = {
    "followup": "You asked me to check in on {topic} today. Want to pick it up?",
    "refused_consent": "I only set a check-in when you've said yes to it.",
    "refused_topic": "I can't keep a check-in on that.",
    "arc_empty": "A quiet week. Nothing to look back on yet.",
}

HORIZONS = ("turn", "session", "14d", "long")
SHORT_DAYS = 14
ARC_DAYS = 7
MAX_PENDING = 5
MAX_AHEAD_DAYS = 60
FOLLOWUP = "followup"  # the nudge moment

CONSENT = re.compile(r"^\s*(yes|yeah|yep|yup|sure|ok|okay|please do|do it|go ahead|haan|ha|sounds good|that works|"
                     r"yes please|please)\b", re.I)
REFUSAL = re.compile(r"\b(no|not|don'?t|do not|never|nope|nah|stop|cancel)\b", re.I)


# ---------------- pure: horizons ----------------

def is_consent(text: str) -> bool:
    """An explicit yes, in a short message, with no refusal word in it ("yes but don't remind me" is not a yes)."""
    t = (text or "").strip()
    return bool(t) and len(t) <= 80 and bool(CONSENT.match(t)) and not REFUSAL.search(t)


def resolve_horizon(asked: str | None, dated_end: float | None, learned_day: float) -> tuple[str, float | None]:
    """(horizon, expires_day) for a memory being saved. A date the gate already found wins as the end; with none, the
    horizon sets it. No horizon asked: a dated fact is 14d if it ends within 14 days, else long; an undated one is long."""
    h = asked if asked in HORIZONS else None
    if h is None:
        h = "14d" if dated_end is not None and dated_end - learned_day <= SHORT_DAYS else "long"
    if h == "14d":
        end = learned_day + SHORT_DAYS
        return h, min(dated_end, end) if dated_end is not None else end
    if h == "session":
        return h, dated_end
    return h, dated_end  # long (and turn, which is never stored)


def alive(horizon: str | None, expires_day: float | None, thread_id: str | None, today: float,
          open_threads: set[str]) -> bool:
    """Is a memory still recalled? Matches tidy(): a row ends when its day is before today."""
    if horizon == "session" and thread_id is not None and thread_id not in open_threads:
        return False
    return expires_day is None or expires_day >= today


# ---------------- memory hooks (called by memory_store only when the flag is on) ----------------

def before_save(cand: dict) -> str | None:
    """A reason to refuse, or None. An in-turn memory is for the message only and is never stored; a session memory
    needs the conversation it lives in."""
    h = cand.get("horizon")
    if h not in (None, *HORIZONS):
        return f"horizon must be one of {', '.join(HORIZONS)}"
    if h == "turn":
        return "that is for this message only, so I won't keep it"
    return None


def stamp(row: dict, cand: dict, dated_end: float | None, learned_day: float) -> None:
    """After the row is written: give it its horizon and its end. Mutates row in place for the caller."""
    h, end = resolve_horizon(cand.get("horizon"), dated_end, learned_day)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_memory SET horizon=%s, expires_day=%s WHERE id=%s", (h, end, row["id"]))
    row["horizon"], row["expires_day"] = h, end


def filter_alive(sid: str, rows: list[dict]) -> list[dict]:
    """Recall: leave out rows past their horizon, even before the tidy job has marked them expired."""
    if not rows:
        return rows
    from prototype.api import threads

    today = threads.clock(sid)
    with db.cursor() as cur:
        cur.execute("SELECT id, horizon FROM p1_memory WHERE student_id=%s AND status='active'", (sid,))
        hz = {r["id"]: r["horizon"] for r in cur.fetchall()}
        cur.execute("SELECT id FROM p1_threads WHERE student_id=%s AND status='open'", (sid,))
        open_threads = {r["id"] for r in cur.fetchall()}
    return [r for r in rows if alive(hz.get(r["id"]), r.get("expires_day"), r.get("thread_id"), today, open_threads)]


def sweep(sid: str) -> int:
    """Mark active rows past their horizon expired (tidy calls this with the flag on)."""
    from prototype.api import memory_store

    live = memory_store.rows(sid, raw=True)
    keep = {r["id"] for r in filter_alive(sid, live)}
    n = 0
    for r in live:
        if r["id"] not in keep:
            memory_store._set_status(sid, r["id"], "expired", "code")
            n += 1
    return n


# ---------------- follow-ups ----------------

def _consent_turn(cur, sid: str, turn_id: int) -> dict | None:
    """The student's own yes: a real, unredacted student turn of this student that reads as consent."""
    cur.execute("SELECT id, student_id, role, text, thread_id, redacted FROM p1_turns WHERE id=%s", (turn_id,))
    t = cur.fetchone()
    if (t is None or t["student_id"] != sid or t["role"] != "student" or t["redacted"]
            or (t["text"] or "").strip() == "[forgotten]" or not is_consent(t["text"])):
        return None
    return dict(t)


def create_followup(sid: str, topic: str, due_day: float, consent_turn_id: int,
                    memory_id: int | None = None) -> tuple[dict | None, str | None]:
    """(row, None) or (None, why). Refused unless the student said yes in a stored conversation to an offer."""
    if not enabled():
        return None, "off"
    from prototype.api import memory_store, nudges, threads

    topic = " ".join((topic or "").split())[:80]
    if not topic:
        return None, TEXT["refused_topic"]
    if memory_store.paused(sid):
        return None, "memory is paused on your You page"
    clean, _ = mem.check("goals", mem.slug(topic) or "followup", topic, topic)  # health, sleep, eating, names: never
    if clean is None:
        return None, TEXT["refused_topic"]
    today = threads.clock(sid)
    if not (today <= due_day <= today + MAX_AHEAD_DAYS):
        return None, f"the date must fall in the next {MAX_AHEAD_DAYS} days"
    text = nudges._clean(TEXT["followup"].format(topic=topic))
    if not text:
        return None, TEXT["refused_topic"]
    with db.cursor() as cur:
        t = _consent_turn(cur, sid, consent_turn_id)
        if t is None or not t["thread_id"] or str(t["thread_id"]).startswith("off_"):
            return None, TEXT["refused_consent"]
        cur.execute("SELECT text FROM p1_turns WHERE thread_id=%s AND role='professor' AND id < %s ORDER BY id DESC "
                    "LIMIT 1", (t["thread_id"], t["id"]))
        offer = cur.fetchone()
        if offer is None or "?" not in (offer["text"] or ""):  # the yes answered an offer, not nothing
            return None, TEXT["refused_consent"]
        cur.execute("SELECT id FROM p1_followups WHERE student_id=%s AND consent_turn_id=%s AND topic=%s", (sid, t["id"],
                                                                                                          topic))
        if (dup := cur.fetchone()) is not None:
            return get_followup(sid, dup["id"]), None
        cur.execute("SELECT count(*) AS n FROM p1_followups WHERE student_id=%s AND status='pending'", (sid,))
        if cur.fetchone()["n"] >= MAX_PENDING:
            return None, f"{MAX_PENDING} check-ins at a time is the limit; cancel one first"
        cur.execute("INSERT INTO p1_followups (student_id, topic, text, due_day, consent_turn_id, thread_id, memory_id, "
                    "created_day) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (sid, topic, text, float(due_day), t["id"], t["thread_id"], memory_id, today))
        fid = cur.fetchone()["id"]
    return get_followup(sid, fid), None


def get_followup(sid: str, fid: int) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT id, topic, text, due_day, consent_turn_id, thread_id, memory_id, status, nudge_id, "
                    "created_day FROM p1_followups WHERE student_id=%s AND id=%s", (sid, fid))
        r = cur.fetchone()
    return dict(r) if r else None


def list_followups(sid: str, statuses: tuple[str, ...] = ("pending", "fired")) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, topic, text, due_day, status, nudge_id FROM p1_followups WHERE student_id=%s "
                    "AND status = ANY(%s) ORDER BY due_day, id", (sid, list(statuses)))
        return [dict(r) for r in cur.fetchall()]


def cancel_followup(sid: str, fid: int) -> bool:
    with db.cursor() as cur:
        cur.execute("UPDATE p1_followups SET status='cancelled' WHERE student_id=%s AND id=%s AND status='pending' "
                    "RETURNING id", (sid, fid))
        return cur.fetchone() is not None


def fire_due(sid: str, thread_id: str | None = None) -> list[dict]:
    """On or after its day, a pending follow-up whose consent is still on file becomes a nudge, once. Without consent
    it is deleted and nothing is shown. If the nudge can't be raised now (caps), it stays pending for the next visit."""
    if not enabled():
        return []
    from prototype.api import memory_store, nudges, threads

    if memory_store.paused(sid):
        return []
    today = threads.clock(sid)
    made = []
    with db.cursor() as cur:
        cur.execute("SELECT id, topic, text, consent_turn_id FROM p1_followups WHERE student_id=%s AND status='pending' "
                    "AND due_day <= %s ORDER BY due_day, id", (sid, today))
        due = [dict(r) for r in cur.fetchall()]
    for f in due:
        with db.cursor() as cur:
            ok = _consent_turn(cur, sid, f["consent_turn_id"]) is not None
            if not ok:
                cur.execute("DELETE FROM p1_followups WHERE id=%s", (f["id"],))
                continue
        n = nudges._raise(sid, FOLLOWUP, {"followup_id": f["id"]}, f["text"], thread_id)
        if n is None:
            continue
        with db.cursor() as cur:
            cur.execute("UPDATE p1_followups SET status='fired', nudge_id=%s, picked_up_at=now() WHERE id=%s",
                        (n["id"], f["id"]))
        made.append({**n, "followup_id": f["id"]})
    return made


def purge(cur, sid: str, *, memory_ids: list[int] | None = None, words: list[str] | None = None,
          everything: bool = False) -> int:
    """Forget's reach into this feature, inside Forget's transaction and never behind the flag (a follow-up made
    with the flag on must still go after the flag is turned off). Deletes follow-ups whose consent turn is blanked or
    gone, about a forgotten memory, or naming a forgotten word (all of them with everything=True); the nudges they made;
    and the student's weekly arcs (rebuilt later from what is left)."""
    cur.execute("SELECT to_regclass('p1_followups') IS NOT NULL AS ok")
    if not cur.fetchone()["ok"]:
        return 0
    rx = r"\m(" + "|".join(re.escape(w) for w in words) + r")\M" if words else None
    cur.execute("SELECT f.id, f.nudge_id FROM p1_followups f LEFT JOIN p1_turns t ON t.id = f.consent_turn_id "
                "WHERE f.student_id=%s AND (%s OR t.id IS NULL OR t.redacted OR t.text = '[forgotten]' "
                "OR f.memory_id = ANY(%s::bigint[]) OR (%s::text IS NOT NULL AND (f.topic ~* %s OR f.text ~* %s)))",
                (sid, everything, memory_ids or [], rx, rx, rx))
    rows = cur.fetchall()
    ids = [r["id"] for r in rows]
    nudge_ids = [r["nudge_id"] for r in rows if r["nudge_id"]]
    if ids:
        cur.execute("DELETE FROM p1_followups WHERE id = ANY(%s)", (ids,))
    cur.execute("DELETE FROM p1_nudges WHERE student_id=%s AND moment=%s AND (%s OR id = ANY(%s))",
                (sid, FOLLOWUP, everything, nudge_ids))
    cur.execute("DELETE FROM p1_weekly_arc WHERE student_id=%s", (sid,))
    return len(ids)


# ---------------- the weekly arc ----------------

def build_arc(events: list[dict], memories: list[dict], followups: list[dict], today: float,
              tombstoned: set[str]) -> dict:
    """Pure. events: p1_events rows (kind, t_days); memories: live rows (id, type, name, description, learned_day);
    followups: fired or pending rows (status, created_day); tombstoned: tomb() hashes of forgotten names. A memory that
    is forgotten, or that the gate would refuse today, never appears. Counts come from events, never from words."""
    from prototype.api.forget import tomb

    lo = today - ARC_DAYS
    ev = [e for e in events if lo < float(e["t_days"]) <= today]
    answers = [e for e in ev if e["kind"] == "answer_given"]
    new = []
    for m in memories:
        if m.get("learned_day") is None or not (lo < float(m["learned_day"]) <= today):
            continue
        if tomb(m["name"]) in tombstoned:
            continue
        if mem.check(m["type"], m["name"], m["description"], m.get("body") or m["description"])[0] is None:
            continue  # no-creep: health, sleep, eating and the rest never reach a summary
        new.append({"id": m["id"], "type": m["type"], "text": m["description"]})
    made = [f for f in followups if f.get("created_day") is not None and lo < float(f["created_day"]) <= today]
    arc = {
        "from_day": round(lo, 2), "to_day": round(today, 2),
        "answers": len(answers),
        "answers_right": sum(1 for e in answers if (e.get("data") or {}).get("correct") is True),
        "hints": sum(1 for e in ev if e["kind"] == "hint_given"),
        "sessions": sum(1 for e in ev if e["kind"] == "session_started"),
        "days_active": len({int(float(e["t_days"])) for e in ev}),
        "new_memories": new[:10],
        "checkins_made": len(made),
        "checkins_picked_up": sum(1 for f in made if f.get("status") == "fired"),
    }
    arc["empty"] = not (arc["answers"] or arc["hints"] or arc["sessions"] or new or made)
    return arc


def rebuild_weekly(sid: str) -> dict:
    """Rebuild this student's arc for the week ending today and store it (one per week). Callable by the jobs worker,
    the admin hook and tests. Reads only events and live memories, so a forgotten item cannot come back through it."""
    from prototype.api import memory_store, threads
    from prototype.api.forget import tomb  # noqa: F401

    today = threads.clock(sid)
    with db.cursor() as cur:
        cur.execute("SELECT kind, t_days, data FROM p1_events WHERE student_id=%s AND t_days > %s ORDER BY id",
                    (sid, today - ARC_DAYS))
        events = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT status, created_day FROM p1_followups WHERE student_id=%s AND status IN ('pending','fired')",
                    (sid,))
        fups = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT name FROM p1_memory_tombstones WHERE student_id=%s", (sid,))
        tombs = {r["name"] for r in cur.fetchall()}
    live = [] if memory_store.paused(sid) else memory_store.rows(sid)
    arc = build_arc(events, live, fups, today, tombs)
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_weekly_arc (student_id, week_end_day, arc, built_day) VALUES (%s,%s,%s,%s) "
                    "ON CONFLICT (student_id, week_end_day) DO UPDATE SET arc=EXCLUDED.arc, built_day=EXCLUDED.built_day, "
                    "created_at=now()", (sid, int(today), Jsonb(arc), today))
    return arc


def latest_arc(sid: str) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT arc, week_end_day, built_day FROM p1_weekly_arc WHERE student_id=%s "
                    "ORDER BY week_end_day DESC LIMIT 1", (sid,))
        r = cur.fetchone()
    return {**r["arc"], "week_end_day": r["week_end_day"]} if r else None


def _register_jobs() -> None:
    from prototype.api import jobs

    @jobs.handler("weekly_arc")
    def _arc(key: str, payload: dict) -> None:
        if enabled():
            rebuild_weekly(key)


_register_jobs()


# ---------------- routes (404 while the flag is off) ----------------

class FollowupIn(BaseModel):
    topic: str = Field(max_length=80)
    due_in_days: float = Field(ge=0, le=MAX_AHEAD_DAYS)
    consent_turn_id: int
    memory_id: int | None = None


def _gate(sid: str) -> str:
    from prototype.api.engine import world

    if not enabled():
        raise HTTPException(404, "not found")
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return sid


@router.get("/api/students/{sid}/followups")
def followups_list(sid: str) -> list[dict]:
    return list_followups(_gate(sid))


@router.post("/api/students/{sid}/followups")
def followups_create(sid: str, body: FollowupIn) -> dict:
    from prototype.api import threads

    sid = _gate(sid)
    row, why = create_followup(sid, body.topic, threads.clock(sid) + body.due_in_days, body.consent_turn_id,
                               body.memory_id)
    if row is None:
        raise HTTPException(422, why or "refused")
    return row


@router.post("/api/students/{sid}/followups/{fid}/cancel")
def followups_cancel(sid: str, fid: int) -> dict:
    if not cancel_followup(_gate(sid), fid):
        raise HTTPException(404, "no such pending check-in")
    return {"ok": True}


@router.get("/api/students/{sid}/weekly-arc")
def arc_get(sid: str) -> dict:
    return latest_arc(_gate(sid)) or {"empty": True, "text": TEXT["arc_empty"]}


@router.post("/api/admin/continuity/run")
def admin_run(student_id: str, what: str = "arc") -> dict:
    """Test and admin hook: fire due follow-ups, rebuild the arc, or sweep expired memories now."""
    sid = _gate(student_id)
    if what == "fire":
        return {"fired": fire_due(sid)}
    if what == "sweep":
        return {"expired": sweep(sid)}
    if what == "arc":
        return rebuild_weekly(sid)
    raise HTTPException(422, "what must be fire, arc or sweep")
