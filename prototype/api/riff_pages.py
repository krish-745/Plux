"""Read models for the Plan v1 and Today v2 riff pages. Pure projections of the planner, the calendar, the academic
record and the evidence log: no model call, no randomness (the plan and personalisation stay algorithmic).

  GET  /plan/days             the seven days of the week, each with its sessions (from the planner's blocks)
  GET  /plan/degree           every term: the record for finished terms, the plan for the rest, SPI and credits
  GET  /goals/overview        the catalogue's goals with the student's own proven count against each
  GET  /deck                  today's Daily Deck (the challenges route, with topic names); 403 while the flag is off
  POST /deck/answer           answer a deck card; the reply adds the right answer and the worked solution
  GET  /packs                 bronze, silver and gold: proof-days toward each, ready or charging
  POST /packs/{tier}/open     open a ready pack (recorded, so it charges again from that day)
"""

from __future__ import annotations

import math
from datetime import date

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb

from prototype.api import calendar_research, challenges, db, goal_graphs, kg_read, progress, strength, topic_course, views
from prototype.api.engine import world
from prototype.api.explain import goal_name, topic_name

router = APIRouter(prefix="/api/students/{sid}", tags=["riff pages"])

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_pack_opens (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  tier text NOT NULL CHECK (tier IN ('bronze', 'silver', 'gold')),
  day double precision NOT NULL CHECK (day >= 0)
);
CREATE INDEX IF NOT EXISTS p1_pack_opens_student ON p1_pack_opens (student_id, tier, id);
ALTER TABLE p1_pack_opens ADD COLUMN IF NOT EXISTS contents jsonb;
"""

# tier -> (proof-days needed, inside how many days, the generic wording; `pack_contents` names this student's own)
PACKS = {
    "bronze": (2, 3, ["3 recall cards on your shakiest skills", "A hard one on your goal", "20 chalk"]),
    "silver": (4, 7, ["A mock round seat in Arena", "A one-pager on your weakest topic", "60 chalk"]),
    "gold": (12, 30, ["A full Studio room", "A semester one-pager", "200 chalk"]),
}
CHALK = {"bronze": 20, "silver": 60, "gold": 200}
PACK_WORD = {"bronze": "Bronze", "silver": "Silver", "gold": "Gold"}
GOAL_REASONS = {"GOAL_PATH", "GOAL_GAP", "OPTION_A"}
REVIEW_REASONS = {"REVIEW", "BRIDGE_VERIFY"}
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _clock_time(minute: int) -> str:
    h, m = divmod(int(minute), 60)
    return f"{(h % 12) or 12}{f':{m:02d}' if m else ''} {'am' if h < 12 else 'pm'}"


DEMO_EVENING = 19 * 60 + 40  # the time of day shown when the student's clock sits on a whole day (no time of its own)


def _hhmm(minute: int) -> str:
    h, m = divmod(int(minute), 60)
    return f"{h:02d}:{m:02d}"


def now_minute(clock: float) -> tuple[int, str]:
    """The demo clock's time of day in minutes and where it came from: the clock's own fraction of a day, or the fixed
    demo evening when the clock is on a whole day."""
    frac = clock - math.floor(clock)
    if frac > 1e-9:
        return int(round(frac * 1440)) % 1440, "clock"
    return DEMO_EVENING, "demo_evening"


def free_windows(slots: list[dict], on: str, booked: list[tuple[int, int]], after: int | None = None) -> list[dict]:
    """The day's free windows (the student's or the seeded evening ones, on that weekday) minus booked sessions, and
    from `after` on when given (today, from now)."""
    weekday = date.fromisoformat(on).weekday()
    spans = sorted([s["start_minute"], s["end_minute"]] for s in slots if s["kind"] == "free" and s["weekday"] == weekday)
    merged: list[list[int]] = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    cuts = sorted(booked) + ([(0, after)] if after is not None else [])
    for a, b in cuts:
        merged = [[x, y] for lo, hi in merged for x, y in ((lo, min(hi, a)), (max(lo, b), hi)) if x < y]
    return [{"from": _hhmm(a), "minutes": b - a} for a, b in merged if b - a >= 5]


def _label(day: dict) -> dict | None:
    """The one calendar word a day carries: a holiday, an exam, or an event. None when the day is plain."""
    holiday = day.get("holiday")
    if holiday:
        word = holiday if isinstance(holiday, str) else holiday.get("name") or holiday.get("label") or "Holiday"
        return {"word": str(word), "kind": "holiday"}
    for item in day.get("assessments") or []:
        if item.get("kind") == "exam":
            return {"word": "Exam", "kind": "exam"}
    if day.get("kept_free"):  # a day the student keeps free (calendar_busy): its own word, like a holiday's
        return {"word": day["kept_free"]["word"], "kind": "event"}
    for event in day.get("events") or []:
        word = event.get("label") or event.get("event")
        if word:
            return {"word": str(word), "kind": "event"}
    return None


def _busy(slots: list[dict], day: dict) -> str | None:
    """'Classes 9 am to 5 pm' from the student's own class slots; None when they gave none."""
    names = {n: i for i, n in enumerate(calendar_research.WEEKDAYS)}
    effective = names.get(day.get("class_timetable"))
    mine = [s for s in slots if s["kind"] == "class" and s["weekday"] == effective]
    if not mine:
        return None
    return f"Classes {_clock_time(min(s['start_minute'] for s in mine))} to {_clock_time(max(s['end_minute'] for s in mine))}"


def _session_kind(reason: str, exam_week: bool) -> str:
    if exam_week:
        return "revision"
    if reason in REVIEW_REASONS:
        return "review"
    if reason == "REMEDIATION":
        return "practice"
    return "new"


def plan_days(w, sid: str) -> dict:
    """Seven days with sessions. Uses the allocator's clock times when the student gave free windows; otherwise the
    blocks are dealt across the days in plan order against each day's calendar-weighted minutes, with no clock time."""
    wk = views.week(w, sid, rolling=True)  # today first, then the next six days (Plan v3's week, 6 Dec)
    cal = wk["calendar"]
    targets = cal.get("day_targets") or []
    schedule = cal.get("schedule") or {}
    blocks = {b["topic"]: b for b in wk["blocks"]}
    placed: dict[str, list[dict]] = {d["on"]: [] for d in cal["days"]}
    label = topic_course.labeller(w, sid)  # the real course (code and name), else the goal: never a placeholder

    def session(block: dict, at: int | None = None, minutes: int | None = None) -> dict:
        out = {"id": f"blk-{block['topic']}", "t": block["topic_name"], **label(block["topic"]),
               "m": minutes if minutes is not None else block["minutes"],
               "kind": _session_kind(block["reason"], bool(wk["exam_week"])), "card": block["topic"],
               "card_id": block.get("card_id")}
        if at is not None:
            out["at"] = _clock_time(at)
        return out

    unscheduled: list[str] = []
    booked: dict[str, list[tuple[int, int]]] = {d["on"]: [] for d in cal["days"]}
    if schedule.get("status") == "scheduled":
        for s in schedule["sessions"]:
            b = blocks.get(s["topic"])
            if b and s["on"] in placed:
                placed[s["on"]].append(session(b, s["start_minute"], s["end_minute"] - s["start_minute"]))
                booked[s["on"]].append((s["start_minute"], s["end_minute"]))
        unscheduled = list(schedule.get("unscheduled") or [])
        why = dict(schedule.get("reasons") or {})
    else:
        why = {}
        remaining = [max(0, int(t["minutes"])) for t in targets]
        cursor = next((i for i, d in enumerate(cal["days"]) if d["on"] == cal["today"]), 0)
        # 6 Dec: the targets share the whole weekly budget; when the week's blocks come to less, filling each day to
        # its full target piles them on the first days and leaves the last ones empty. Scale the targets from today on
        # to what is planned (a block that no longer fits anywhere goes on the roomiest day), so the week spreads over all its days.
        ahead = sum(remaining[cursor:])
        planned = sum(b["minutes"] for b in wk["blocks"])
        if ahead and planned < ahead:
            k = min(1.0, planned / ahead)
            remaining = [r if i < cursor else int(round(r * k)) for i, r in enumerate(remaining)]
        for b in wk["blocks"]:
            need = b["minutes"]
            # first fit from today: a block goes on the earliest day with room for it, so a long block that skips a
            # short day leaves that day's room to the small blocks after it (today was coming out empty, 6 Dec)
            fit = next((i for i in range(cursor, len(remaining)) if remaining[i] >= need), None)
            if fit is None:
                # bigger than any day's room: the roomiest day takes it
                tail = [(remaining[i], -i) for i in range(cursor, len(remaining)) if remaining[i] > 0]
                fit = -max(tail)[1] if tail else None
            if fit is None:
                unscheduled.append(b["topic"])
                why[b["topic"]] = "no study time left this week from today"
                continue
            remaining[fit] -= need
            placed[cal["days"][fit]["on"]].append(session(b))
    today = cal["today"]
    now, now_source = now_minute(w.clock(sid))
    slots = cal.get("slots") or []
    days = []
    for d in cal["days"]:
        on = date.fromisoformat(d["on"])
        days.append({"on": d["on"], "d": "Today" if d["on"] == today else WEEKDAYS[on.weekday()],
                     "date": f"{WEEKDAYS[on.weekday()]} {on.day}" if d["on"] == today else str(on.day),
                     "label": _label(d), "busy": _busy(cal.get("slots") or [], d), "kept_free": d.get("kept_free"),
                     "sessions": placed[d["on"]],
                     # free time left that day (today: from now on), e.g. [{"from": "20:30", "minutes": 25}]
                     "free_windows": [] if d["on"] < today else free_windows(
                         slots, d["on"], booked[d["on"]], now if d["on"] == today else None)})
    # `minutes` is what sits on the days (from today on); late in the week less fits than the week's kept blocks, the
    # rest are in `unscheduled`. `planned_minutes` is the week's kept blocks.
    placed_minutes = sum(s["m"] for d in days for s in d["sessions"])
    return {"version": wk["version"], "today": today, "now": _hhmm(now), "now_source": now_source,
            "budget_minutes": wk["budget_minutes"], "minutes": placed_minutes,
            "planned_minutes": wk["minutes"],
            "exam_week": wk["exam_week"], "schedule_status": schedule.get("status") or "scheduled", "days": days,
            "classes_known": schedule.get("classes_known"),  # false: placed in the free windows without a class list
            "unscheduled": [{"topic": t, "name": topic_name(t),
                             "reason": why.get(t) or (schedule.get("reasons") or {}).get(t)} for t in unscheduled]}


def _kind(row: dict) -> str:
    if row.get("slot"):
        return "Slot"
    if row.get("compulsory"):
        return "Compulsory"
    return "Elective" if "elective" in str(row.get("type") or "").lower() else "Compulsory"


def degree(w, sid: str) -> dict:
    """Finished terms from the academic record (SPI = credit-weighted grade on a 10-point scale, passed courses only),
    the current and later terms from the semester plan."""
    p = w.profile(sid)
    names = kg_read.course_names()
    by_term: dict[int, list] = {}
    for r in w.store.latest_academic_record(sid):
        by_term.setdefault(int(r.term), []).append(r)
    plan = views.semester(w, sid)
    planned = {int(s["semester"]): s for s in plan["semesters"]}
    terms = []
    for n in sorted(set(by_term) | set(planned) | set(range(1, int(p.current_semester) + 1))):
        state = "done" if n < p.current_semester else "now" if n == p.current_semester else "ahead"
        rows = by_term.get(n, [])
        if state == "done" and rows:
            passed = [r for r in rows if r.result == "passed" and r.credits > 0]
            cr = sum(r.credits for r in passed)
            spi = round(sum(r.credits * r.grade * 10 / r.grade_scale for r in passed) / cr, 2) if cr else None
            courses = [{"code": r.course_code, "t": (names.get(r.course_code) or {}).get("name") or r.course_code,
                        "kind": "Compulsory"} for r in rows]
            terms.append({"n": f"Sem {n}", "term": n, "state": state, "spi": spi, "credits": cr, "courses": courses})
        elif n in planned:
            s = planned[n]
            terms.append({"n": f"Sem {n}", "term": n, "state": state, "spi": None, "credits": s["credits"],
                          "courses": [{"code": c["code"], "t": c["name"], "kind": _kind(c)} for c in s["courses"]]})
        elif state == "done":
            terms.append({"n": f"Sem {n}", "term": n, "state": state, "spi": None,
                          "credits": p.credits_done_by_term.get(n, 0), "courses": []})
    done = sum(r.credits for rows in by_term.values() for r in rows if r.result == "passed") or sum(p.credits_done_by_term.values())
    ahead = sum(t["credits"] for t in terms if t["state"] != "done")
    # No stored CPI target exists, so the one real bar is the highest CGPA gate on a course still ahead (None when none).
    gates = [float(c.min_cgpa) for t in terms if t["state"] != "done" for row in t["courses"]
             if (c := w.kg.courses.get(row["code"])) and c.min_cgpa]
    target = {"cpi": max(gates) if gates else None, "cpi_source": "highest CGPA gate on a course ahead" if gates else None,
              "credits": done + ahead}
    return {"cpi": round(p.cgpa, 2) if p.cgpa_known else None, "target": target, "credits_done": done, "credits_planned_ahead": ahead,
            "current_semester": p.current_semester, "last_semester": p.last_semester, "terms": terms,
            "ask": plan.get("ask")}


def goals_overview(w, sid: str) -> dict:
    """Every goal in the catalogue, the student's own first: how many of its target topics are proven. Interest and the
    evidence stay separate (the evidence is the only number here)."""
    p = w.profile(sid)
    states = strength.core_states(w, sid)
    own = list(dict.fromkeys([p.goal_id, *p.goal_ids]))
    _claimed, checked = progress.outside_status(sid)  # an outside skill counts as proven once its return check passed
    out = []
    for gid, goal in w.kg.goals.items():
        targets = list(goal.targets)
        ext = [t for t in w.kg.ext_goal_targets.get(gid, {}) if t not in goal.targets]
        scope = goal_graphs.plan_scope(w.kg, gid)
        total = sum(goal.weights.get(t, 1.0) for t in targets) + len(ext)
        in_course = sum(1 for t in targets if t in states and states[t].proficiency_demonstrated)
        outside_proven = sum(1 for t in ext if t in checked)
        share = sum(goal.weights.get(t, 1.0) for t in targets if t in states and states[t].proficiency_demonstrated)
        out.append({"id": gid, "name": goal.name, "lead": gid == p.goal_id, "own": gid in own,
                    "ready": round(100 * (share + outside_proven) / total) if total else 0,
                    "proven": in_course + outside_proven, "of": len(targets) + len(ext),
                    "outside_proven": outside_proven, "outside_of": len(ext),
                    "mapped": scope["mapped"], "plan_mode": scope["plan_mode"]})
    out.sort(key=lambda g: (own.index(g["id"]) if g["own"] else len(own), g["name"]))
    return {"goal_id": p.goal_id, "goals": out}


def proof_days(w, sid: str) -> set[int]:
    return {math.floor(e.timestamp_days) for e in w.store.events(sid) if e.raw_score >= progress.PASS}


def _shaky(w, sid: str, n: int = 3) -> list[str]:
    """Topic ids the student has been checked on and not yet proven, weakest first (ties by id, so it is stable)."""
    states = strength.core_states(w, sid)
    pool = [(st.p_mastery, t) for t, st in states.items()
            if t in w.kg.micro and st.assessments_taken > 0 and not st.proficiency_demonstrated]
    return [t for _, t in sorted(pool)[:n]]


def pack_contents(w, sid: str, tier: str) -> list[str]:
    """What a pack holds for this student: named from their own checks, goal and rewards. Deterministic: the same
    evidence gives the same list, so what GET shows is what opening hands over. Falls back to the generic wording."""
    generic = PACKS[tier][2]
    p = w.profile(sid)
    goal = goal_name(p.goal_id) if p.goal_id else ""
    shaky = [topic_name(t) for t in _shaky(w, sid)]
    chalk = f"{CHALK[tier]} chalk"
    if tier == "bronze":
        cards = f"3 recall cards on {', '.join(shaky)}" if shaky else generic[0]
        return [cards, f"A hard one on {goal}" if goal else generic[1], chalk]
    if tier == "silver":
        return [f"A mock round seat in Arena for {goal}" if goal else generic[0],
                f"A one-pager on {shaky[0]}" if shaky else generic[1], chalk]
    return ["A full Studio room", f"A semester one-pager on {goal}" if goal else generic[1], chalk]


def packs(w, sid: str) -> dict:
    today = math.floor(w.clock(sid))
    days = proof_days(w, sid)
    with db.cursor() as cur:
        cur.execute("SELECT tier, max(day) AS day FROM p1_pack_opens WHERE student_id=%s GROUP BY tier", (sid,))
        opened = {r["tier"]: r["day"] for r in cur.fetchall()}
    out = []
    for tier, (need, window, _generic) in PACKS.items():
        since = max(today - window + 1, math.floor(opened[tier]) + 1 if tier in opened else 0)
        have = sum(1 for d in days if since <= d <= today)
        out.append({"tier": tier, "word": PACK_WORD[tier], "every": f"{need} proof-days in {window} days",
                    "have": min(have, need), "need": need, "ready": have >= need,
                    "contents": pack_contents(w, sid, tier),
                    "opened_day": math.floor(opened[tier]) if tier in opened else None})
    return {"day": today, "packs": out}


@router.get("/plan/days")
def get_plan_days(sid: str) -> dict:
    w = world()
    with w.lock:
        return plan_days(w, sid)


@router.get("/plan/degree")
def get_degree(sid: str) -> dict:
    w = world()
    with w.lock:
        return degree(w, sid)


@router.get("/goals/overview")
def get_goals_overview(sid: str) -> dict:
    w = world()
    with w.lock:
        return goals_overview(w, sid)


@router.get("/packs")
def get_packs(sid: str) -> dict:
    w = world()
    with w.lock:
        return packs(w, sid)


@router.post("/packs/{tier}/open")
def open_pack(sid: str, tier: str) -> dict:
    if tier not in PACKS:
        raise HTTPException(404, f"no {tier} pack")
    w = world()
    with w.lock:
        state = packs(w, sid)
        if not next(p for p in state["packs"] if p["tier"] == tier)["ready"]:
            raise HTTPException(409, "that pack is still charging")
        contents = next(p for p in state["packs"] if p["tier"] == tier)["contents"]
        with db.cursor() as cur:  # one open per tier per day: a repeat tap is refused, never recorded twice
            cur.execute("SELECT 1 FROM p1_pack_opens WHERE student_id=%s AND tier=%s AND day >= %s",
                        (sid, tier, math.floor(w.clock(sid))))
            if cur.fetchone():
                raise HTTPException(409, "that pack is already open")
            cur.execute("INSERT INTO p1_pack_opens (student_id, tier, day, contents) VALUES (%s,%s,%s,%s)",
                        (sid, tier, w.clock(sid), Jsonb(contents)))
        return {**packs(w, sid), "opened": {"tier": tier, "contents": contents}}


@router.get("/deck")
def get_deck(sid: str) -> dict:
    """The Daily Deck is `challenges.daily` (same flag, same draw), with each card's topic named for the screen."""
    deck = challenges.daily(sid)
    return {**deck, "cards": [{**c, "topic_name": topic_name(c["topic"])} for c in deck["cards"]]}


@router.post("/deck/answer")
def answer_deck(sid: str, body: challenges.DeckAnswer) -> dict:
    """Grade through the challenges route, then show what the card asked for: the answer and its worked solution.
    Revealed only for a card the student has now answered; the grading itself is unchanged."""
    out = challenges.answer_daily(sid, body)
    key = kg_read.key_for(body.question_id)
    right = sorted(key[0].correct) if key and key[0].format == "mcq" else []
    # the answer text carries a letter ("D. ..."), so the screen is also told which option index is right
    return {**out, "reveal": {**kg_read.item_reveal(body.question_id), "correct_index": right[0] if right else None}}
