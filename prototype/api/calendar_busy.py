"""A student's own busy days: "I have a hackathon on Saturday, move my plan around it".

A busy day keeps 0 (or the given) study minutes. What the day would have held goes to the two nearest days of that
week still ahead (later day first on a tie), split evenly, so the week's study time stays the same. Stored per student,
the way the admin's calendar overrides are stored for everyone (p1_calendar_overrides); calendar_student.week reads
the rows into the week and day_budgets applies them (reflow). Days in the past, or more than 8 weeks out, are refused.
The student marks a day here directly, or approves Plux's `busy_day` proposal (proposals.py), which calls mark().
"""

from __future__ import annotations

from datetime import date, timedelta
from math import floor

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from prototype.api import db

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_calendar_busy (
  student_id text NOT NULL,
  day date NOT NULL,
  minutes_free integer NOT NULL DEFAULT 0 CHECK (minutes_free BETWEEN 0 AND 1440),
  label text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, day)
);
"""
MAX_AHEAD_DAYS = 56  # 8 weeks
TAKERS = 2  # a busy day's study goes to this many nearby days
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

router = APIRouter(prefix="/api/calendar/student/{sid}/busy", tags=["academic calendar"])


class BusyDay(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: date
    minutes_free: int = Field(0, ge=0, le=600)
    label: str = Field(min_length=1, max_length=60)


def today_of(w, sid: str) -> date:
    """The student's calendar today (their anchor plus their clock), as calendar_student.week counts it."""
    from prototype.api import calendar_student

    return calendar_student.student_anchor(w, sid) + timedelta(days=floor(w.clock(sid)))


def busy_days(sid: str, start: date, end: date) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT day, minutes_free, label FROM p1_calendar_busy "
                    "WHERE student_id=%s AND day BETWEEN %s AND %s ORDER BY day", (sid, start, end))
        return [{"on": r["day"].isoformat(), "minutes_free": r["minutes_free"], "label": r["label"],
                 "word": display(r["label"])} for r in cur.fetchall()]


def display(label: str) -> str:
    """The label as the student said it, with a capital first letter for the calendar ("hackathon" -> "Hackathon")."""
    label = (label or "").strip() or "Busy"
    return label[:1].upper() + label[1:]


def mark_days(days: list[dict], busy: list[dict]) -> None:
    """Put each kept-free day on its calendar day as `kept_free` {label, word, minutes_free}, in place."""
    by_day = {b["on"]: b for b in busy}
    for d in days:
        b = by_day.get(d["on"])
        d["kept_free"] = {"label": b["label"], "word": b["word"], "minutes_free": b["minutes_free"]} if b else None


def refusal(w, sid: str, day: date) -> str | None:
    today = today_of(w, sid)
    if day < today:
        return "that day has already passed"
    if (day - today).days > MAX_AHEAD_DAYS:
        return "only days in the next 8 weeks can be kept free"
    return None


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{WEEKDAYS[d.weekday()]} {d.day}"


def hm(minutes: int) -> str:
    h, m = divmod(int(minutes), 60)
    return f"{h} h {m} min" if h and m else f"{h} h" if h else f"{m} min"


def reflow(calendar_week: dict, targets: list[dict]) -> list[dict]:
    """Apply the week's busy days to day_budgets' targets, in place: a busy day keeps at most its free minutes, and
    the rest goes to the TAKERS nearest days still ahead in the week that are not busy and have study time."""
    busy = {b["on"]: b for b in calendar_week.get("busy") or []}
    if not busy:
        return targets
    start = calendar_week.get("today") or (targets[0]["on"] if targets else "")
    takers = [t for t in targets if t["on"] >= start and t["on"] not in busy and t["minutes"] > 0]
    for t in targets:
        b = busy.get(t["on"])
        if b is None:
            continue
        keep = min(t["minutes"], int(b["minutes_free"]))
        freed = t["minutes"] - keep if t["on"] >= start else 0
        t.update(minutes=keep, busy=b["label"], moved_to=[])
        t["reasons"].append(f"busy: {b['label']}")
        here = date.fromisoformat(t["on"])
        near = sorted(takers, key=lambda x: (abs((date.fromisoformat(x["on"]) - here).days),
                                             x["on"] < t["on"]))[:TAKERS]
        if not freed or not near:
            continue
        near.sort(key=lambda x: x["on"])
        share, extra = divmod(freed, len(near))
        for i, x in enumerate(near):
            add = share + (1 if i < extra else 0)
            if add:
                x["minutes"] += add
                x["reasons"].append(f"time from {_day(t['on'])}")
                t["moved_to"].append({"on": x["on"], "minutes": add})
    return targets


def _week_with(w, sid: str, day: date, extra: dict | None) -> tuple[dict, list[dict]]:
    """The week holding `day`, from today in the current week or from its Monday in a later one, with `extra` as one
    more busy day, and its day targets."""
    from prototype.api import calendar_student

    today = today_of(w, sid)
    monday = day - timedelta(days=day.weekday())
    at = w.clock(sid) + max(0, (monday - today).days)
    cal = calendar_student.week(w, sid, at_clock=at)
    if extra is not None:
        cal["busy"] = [b for b in cal.get("busy") or [] if b["on"] != extra["on"]] + [extra]
    plan_week = w.latest(sid)[1].get("week", {})
    targets = calendar_student.day_budgets(cal, int(plan_week.get("budget_minutes") or plan_week.get("budget") or 0))
    return cal, targets


def preview(w, sid: str, day: date, minutes_free: int, label: str) -> dict:
    """What keeping `day` busy would move: the minutes it frees and where they go, with the words for the card."""
    entry = {"on": day.isoformat(), "minutes_free": minutes_free, "label": label}
    _, targets = _week_with(w, sid, day, entry)
    t = next((x for x in targets if x["on"] == entry["on"]), None)
    moved = (t or {}).get("moved_to") or []
    freed = sum(m["minutes"] for m in moved)
    when = _day(entry["on"])
    keep = (f"Keep {when} free for {label}" if not minutes_free
            else f"Keep only {hm(minutes_free)} for study on {when} ({label})")
    if not freed:
        words = f"{keep}: no study was planned there that needs to move."
    else:
        to = " and ".join(_day(m["on"]) for m in moved)
        words = f"{keep}: its {hm(freed)} of study moves to {to}."
    return {**entry, "freed": freed, "moved_to": moved, "words": words}


def mark(w, sid: str, day: date, minutes_free: int, label: str) -> dict:
    """Keep the day busy (a second mark of the same day replaces it) and return the re-placed week."""
    why = refusal(w, sid, day)
    if why:
        raise ValueError(why)
    pv = preview(w, sid, day, minutes_free, label)
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_busy (student_id, day, minutes_free, label) VALUES (%s,%s,%s,%s) "
                    "ON CONFLICT (student_id, day) DO UPDATE SET minutes_free=EXCLUDED.minutes_free, "
                    "label=EXCLUDED.label, created_at=now()", (sid, day, minutes_free, label))
    return {"busy": pv, "week": _days(w, sid)}


def unmark(w, sid: str, day: date) -> dict:
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_calendar_busy WHERE student_id=%s AND day=%s", (sid, day))
        deleted = cur.rowcount == 1
    return {"deleted": deleted, "week": _days(w, sid)}


def _days(w, sid: str) -> dict:
    from prototype.api import riff_pages

    return riff_pages.plan_days(w, sid)


def _known(sid: str):
    from prototype.api.engine import world

    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, "Student not found")
    return w


@router.post("")
def keep_busy(sid: str, body: BusyDay) -> dict:
    """Mark a day busy (0 or `minutes_free` minutes of study) and re-place the week around it."""
    w = _known(sid)
    try:
        return mark(w, sid, body.date, body.minutes_free, body.label.strip())
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    except KeyError as e:
        raise HTTPException(409, "no plan yet to move around this day") from e


@router.delete("/{day}")
def free_again(sid: str, day: date) -> dict:
    """Undo a busy day: the week goes back to how the calendar weighs it."""
    return unmark(_known(sid), sid, day)
