"""T227 / PLAN G-5: weekly habit rollup over in-product events (PRD v2 03f KNW-25).

Habits come only from `p1_events` and `p1_sessions`, over a rolling 4 weeks. They hold no labels, no mood and
no distress: only `ALLOWED_KINDS` are read, and distress is never stored (PLX-06). The student must opt in
(`p1_instructions.habits_on`). Plux reads the rollup as context, never as proof, and nothing here writes to
mastery or evidence tables. `rollup` and `pattern` are pure functions, and `for_student` reads the DB."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from prototype.api import db

router = APIRouter(prefix="/api/students", tags=["habits"])

ALLOWED_KINDS = {"answer_given", "hint_given", "session_started", "session_ended"}
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
BUCKETS = ("morning", "afternoon", "evening", "night")
SKIP_SHARE = 0.25   # done under a quarter of the plan counts as a skip [untested]
MIN_INSTANCES = 3   # KNW-25: 3 or more instances in 4 weeks [untested]
BANNED = ("tired", "stressed", "sad", "anxious", "lazy", "mood", "feel", "exhausted", "distracted")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_instructions (
  student_id    text PRIMARY KEY,
  memory_paused boolean NOT NULL DEFAULT false,
  updated_at    timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS habits_on boolean NOT NULL DEFAULT false;
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS habits_reset_at timestamptz;
"""  # p1_instructions is memory_store's table; this only adds the opt-in column


def _bucket(hour: int) -> str:
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def _when(v) -> datetime | None:
    if isinstance(v, datetime):
        return v
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v)
        except ValueError:
            return None
    return None


def _week_of(t_days: float, now_days: float) -> int:
    """0 is the 7 days ending at now_days, -1 the 7 before, and so on."""
    return -int((now_days - float(t_days)) // 7)


def _empty(w: int) -> dict:
    return {"week": w, "sessions": 0, "minutes_done": 0, "minutes_planned": 0, "median_session_min": None,
            "hour_buckets": {b: 0 for b in BUCKETS}, "active_days": 0, "skipped": 0,
            "skip_weekdays": {d: 0 for d in WEEKDAYS}}


def rollup(events: list[dict], sessions: list[dict], now_days: float, weeks: int = 4) -> dict:
    """Weekly habit facts, oldest week first. Pure: the same rows always give the same dict."""
    evs = [e for e in events if e.get("kind") in ALLOWED_KINDS and e.get("t_days") is not None
           and float(e["t_days"]) <= now_days and _week_of(e["t_days"], now_days) > -weeks]
    by_sid: dict = defaultdict(list)
    for e in evs:
        by_sid[e.get("session_id")].append(e)
    srow = {s["id"]: s for s in sessions or [] if s.get("id")}

    out = {w: _empty(w) for w in range(-weeks + 1, 1)}
    lengths: dict = defaultdict(list)
    days: dict = defaultdict(set)

    for e in evs:
        days[_week_of(e["t_days"], now_days)].add(int(float(e["t_days"])))

    for sid, rows in by_sid.items():
        if sid is None:
            continue
        start = next((r for r in rows if r["kind"] == "session_started"), None)
        end = next((r for r in reversed(rows) if r["kind"] == "session_ended"), None)
        first = start or rows[0]
        w = _week_of(first["t_days"], now_days)
        wk = out[w]
        d_start, d_end = (start or {}).get("data") or {}, (end or {}).get("data") or {}
        planned = d_start.get("planned_minutes") or d_end.get("planned_minutes") \
            or (srow.get(sid) or {}).get("planned_minutes")
        done = d_end.get("minutes")
        if done is None and start and end:
            a, b = _when(start.get("created_at")), _when(end.get("created_at"))
            if a and b:
                done = max(0.0, (b - a).total_seconds() / 60.0)
        done = float(done or 0)
        wk["sessions"] += 1 if start else 0
        wk["minutes_done"] += round(done)
        wk["minutes_planned"] += round(float(planned or 0))
        if start:
            lengths[w].append(done)
        at = _when(first.get("created_at"))
        if start and at:
            wk["hour_buckets"][_bucket(at.hour)] += 1
        if planned and (not start or done < SKIP_SHARE * float(planned)):
            wk["skipped"] += 1
            if at:
                wk["skip_weekdays"][WEEKDAYS[at.weekday()]] += 1

    # planned sessions with no events at all (never started). A row has no sim day, so its wall-clock start is
    # mapped onto the sim clock with the offset the event log itself shows (created_at minus t_days, median).
    offs = [(_when(e.get("created_at")).timestamp() / 86400.0) - float(e["t_days"])
            for e in events if e.get("t_days") is not None and _when(e.get("created_at"))]
    off = statistics.median(offs) if offs else None
    for sid, s in srow.items():
        if sid in by_sid or not s.get("planned_minutes"):
            continue
        t = s.get("t_days")
        if t is None and off is not None and _when(s.get("started_at")):
            t = _when(s["started_at"]).timestamp() / 86400.0 - off
        if t is None or float(t) > now_days or _week_of(t, now_days) <= -weeks:
            continue
        wk = out[_week_of(t, now_days)]
        wk["minutes_planned"] += round(float(s["planned_minutes"]))
        wk["skipped"] += 1
        at = _when(s.get("started_at"))
        if at:
            wk["skip_weekdays"][WEEKDAYS[at.weekday()]] += 1

    for w, wk in out.items():
        wk["active_days"] = len(days[w])
        if lengths[w]:
            wk["median_session_min"] = round(statistics.median(lengths[w]))
    return {"weeks": [out[w] for w in sorted(out)]}


def _hours(m: int) -> str:
    h = m / 60
    return f"{h:.0f} h" if abs(h - round(h)) < 0.05 else f"{h:.1f} h"


def pattern(r: dict) -> dict | None:
    """KNW-25: at most one pattern about the plan and the calendar, needing MIN_INSTANCES. Never about state."""
    weeks = [w for w in (r or {}).get("weeks", []) if w["sessions"] or w["minutes_planned"]]
    # 1. said vs done: weeks where done differs from planned by a quarter or more, all in one direction
    over = [w for w in weeks if w["minutes_planned"] and w["minutes_done"] >= 1.25 * w["minutes_planned"]]
    under = [w for w in weeks if w["minutes_planned"] and w["minutes_done"] <= 0.75 * w["minutes_planned"]]
    for side, ws in (("more", over), ("less", under)):
        if len(ws) >= MIN_INSTANCES:
            plan = round(statistics.median(w["minutes_planned"] for w in ws))
            done = round(statistics.median(w["minutes_done"] for w in ws))
            line = f"{len(ws)} of the last {len(weeks)} weeks you planned about {_hours(plan)} and did {_hours(done)}."
            offer = f"Set next week's plan to {_hours(done)}?"
            return _ok({"kind": "said_vs_done", "facts": {"weeks": len(ws), "of": len(weeks), "planned_min": plan,
                                                          "done_min": done, "direction": side},
                        "line": line, "offer": offer})
    # 2. skips on one weekday
    skips = Counter()
    for w in weeks:
        skips.update({d: n for d, n in w["skip_weekdays"].items() if n})
    if skips:
        day, n = skips.most_common(1)[0]
        total = sum(w["skipped"] for w in weeks)
        if n >= MIN_INSTANCES:
            return _ok({"kind": "skip_weekday", "facts": {"weekday": day, "skips": n, "total": total},
                        "line": f"{n} of {total} skipped sessions fell on a {day}.",
                        "offer": f"Smaller plan on {day}s?"})
    # 3. study time: most sessions in one part of the day, 3 or more weeks running
    tops = [max(BUCKETS, key=lambda b: w["hour_buckets"][b]) for w in weeks if sum(w["hour_buckets"].values())]
    if tops:
        b, n = Counter(tops).most_common(1)[0]
        if n >= MIN_INSTANCES:
            return _ok({"kind": "study_time", "facts": {"bucket": b, "weeks": n, "of": len(tops)},
                        "line": f"{n} of the last {len(tops)} weeks, most of your sessions were in the {b}.",
                        "offer": f"Put next week's sessions in the {b}?"})
    return None


def _ok(p: dict) -> dict | None:
    text = f"{p['line']} {p['offer']}".lower()
    return None if any(w in text for w in BANNED) else p


# ---------------- DB side ----------------

def _ensure(cur) -> None:
    cur.execute(SCHEMA)


def opted_in(sid: str) -> bool:
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("SELECT habits_on FROM p1_instructions WHERE student_id=%s", (sid,))
        row = cur.fetchone()
    return bool(row and row["habits_on"])


def set_opt_in(sid: str, on: bool) -> None:
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("INSERT INTO p1_instructions (student_id, habits_on) VALUES (%s,%s) "
                    "ON CONFLICT (student_id) DO UPDATE SET habits_on=EXCLUDED.habits_on", (sid, on))


def _rows(sid: str, cur) -> tuple[list[dict], list[dict], float]:
    cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (sid,))
    c = cur.fetchone()
    now = float(c["now_days"]) if c else 0.0
    cur.execute("SELECT session_id, t_days, kind, data, created_at FROM p1_events WHERE student_id=%s ORDER BY id",
                (sid,))
    evs = list(cur.fetchall())
    cur.execute("SELECT id, planned_minutes, started_at, ended_at FROM p1_sessions WHERE student_id=%s", (sid,))
    ses = list(cur.fetchall())
    # "Start learning over" (You page): the rollup reads only what happened after the student's reset
    cur.execute("SELECT habits_reset_at FROM p1_instructions WHERE student_id=%s", (sid,))
    r = cur.fetchone()
    cut = r["habits_reset_at"] if r else None
    if cut is not None:
        evs = [e for e in evs if (_when(e.get("created_at")) or cut) >= cut]
        ses = [x for x in ses if (_when(x.get("started_at")) or cut) >= cut]
    return evs, ses, now


def for_student(sid: str, conn=None) -> dict | None:
    """The rollup and its pattern, or None when the student hasn't opted in. Read-only."""
    if not opted_in(sid):
        return None
    if conn is not None:
        with conn.cursor() as cur:
            evs, ses, now = _rows(sid, cur)
    else:
        with db.cursor() as cur:
            evs, ses, now = _rows(sid, cur)
    r = rollup(evs, ses, now)
    return {"weeks": r["weeks"], "pattern": pattern(r)}


def context_block(sid: str) -> str | None:
    """Plux's habit context: plain facts, or None when off. Never proof of a skill."""
    try:
        h = for_student(sid)
    except Exception:  # noqa: BLE001
        return None
    if not h:
        return None
    parts = [f"week {w['week']}: {w['sessions']} sessions, {w['minutes_done']} of {w['minutes_planned']} planned min"
             for w in h["weeks"]]
    if h["pattern"]:
        parts.append(f"pattern: {h['pattern']['line']}")
    return "; ".join(parts)


class OptIn(BaseModel):
    on: bool


@router.post("/{sid}/habits/opt-in")
def post_opt_in(sid: str, body: OptIn) -> dict:
    set_opt_in(sid, body.on)
    return {"ok": True, "opted_in": body.on}


@router.post("/{sid}/habits/reset")
def post_reset(sid: str) -> dict:
    """"Start learning over": the habit view reads only what happens from now. The events themselves are kept."""
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("INSERT INTO p1_instructions (student_id, habits_reset_at) VALUES (%s, now()) "
                    "ON CONFLICT (student_id) DO UPDATE SET habits_reset_at=now()", (sid,))
    return {"ok": True}


@router.get("/{sid}/habits")
def get_habits(sid: str) -> dict:
    h = for_student(sid)
    if not h:
        return {"opted_in": False, "weeks": [], "line": None}
    p = h["pattern"]
    return {"opted_in": True, "weeks": h["weeks"], "line": p["line"] if p else None,
            "offer": p["offer"] if p else None, "kind": p["kind"] if p else None}
