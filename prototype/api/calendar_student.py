"""Map the engine's relative clock onto a calendar without guessing a cohort."""
import logging
import os
from copy import deepcopy
from datetime import date, datetime, timedelta
from math import ceil, floor

from prototype.api import calendar_research as calendar
from prototype.api.calendar_rules import CALENDAR_RULES
from prototype.api.calendar_routes import _overrides


def today_date() -> date:
    """The real date the calendar anchors on: FUNDA_DEMO_DATE (YYYY-MM-DD) when set, else today in the institute's
    time zone. A student's anchor is written once (on first read, which a reset or a join triggers), so a changed
    FUNDA_DEMO_DATE reaches existing students at the next reset."""
    raw = os.environ.get("FUNDA_DEMO_DATE", "").strip()
    if raw:
        try:
            return date.fromisoformat(raw)
        except ValueError:
            logging.getLogger("funda.calendar").warning("FUNDA_DEMO_DATE=%r is not YYYY-MM-DD; using today", raw)
    return datetime.now(calendar.TIMEZONE).date()


def _profile_cohort(profile, on: date) -> str:
    explicit = calendar._canonical_cohort(getattr(profile, "cohort", None))
    if explicit in ("first_year", "other"):
        return explicit
    intake = getattr(profile, "intake_year", getattr(profile, "entry_year", None))
    if str(intake) == "2026" and on.year >= 2026:
        return "first_year"
    semester = getattr(profile, "current_semester", None)
    if semester == 1 and calendar.AUTUMN_REGISTRATION <= on <= calendar.END:
        return "first_year"
    return "other"


def settings(student_id: str, clock: float, default_cohort: str = "other") -> dict:
    from prototype.api import db

    anchor = today_date() - timedelta(days=floor(clock))
    selected_default = calendar._canonical_cohort(default_cohort) or "other"
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_settings (student_id, anchor_date, cohort) VALUES (%s, %s, %s) "
                    "ON CONFLICT (student_id) DO NOTHING", (student_id, anchor, selected_default))
        cur.execute("SELECT anchor_date, cohort, study_holidays, exam_schedule_known, exam_schedule_period FROM p1_calendar_settings WHERE student_id=%s",
                    (student_id,))
        config = dict(cur.fetchone())
        persisted = calendar._canonical_cohort(config["cohort"])
        if persisted not in ("first_year", "other"):
            persisted = selected_default
        if config["cohort"] != persisted:
            cur.execute("UPDATE p1_calendar_settings SET cohort=%s WHERE student_id=%s", (persisted, student_id))
        config["cohort"] = persisted
        return config


# Day 0 and the real date.
#
# A student's engine clock counts days since their own start (`p1_clock.now_days`). The calendar anchor
# (`p1_calendar_settings.anchor_date`) is the real date of day 0, written once as (real today - floor(clock)) and never
# moved by the admin lab's advance. So `date_of_day(day) = anchor + floor(day)`, and a student who joined today has
# today's real date. `pin_anchor` writes that row when a student joins, so day 0 is the join date and not whenever the
# calendar is first read.


def pin_anchor(student_id: str, clock: float, profile) -> None:
    today = today_date()
    settings(student_id, clock, _profile_cohort(profile, today))


def date_of_day(w, sid: str, day: float, *, anchor: date | None = None) -> str:
    """The calendar date (ISO) of a clock day for this student."""
    if anchor is None:
        clock = w.clock(sid)
        anchor = settings(sid, clock, _profile_cohort(w.profile(sid), today_date()))["anchor_date"]
    return (anchor + timedelta(days=floor(day))).isoformat()


def student_anchor(w, sid: str) -> date:
    clock = w.clock(sid)
    return settings(sid, clock, _profile_cohort(w.profile(sid), today_date()))["anchor_date"]


_SPAN_KINDS = {"exam_mid": "mid_sem_exam", "break": "mid_sem_break", "exam_makeup": "makeup_exam",
               "exam_end": "end_sem_exam", "vacation": "vacation"}


def term_timeline(w, sid: str) -> dict:
    """The student's current term as dates and week numbers (week 1 = the week the term starts), from the academic
    calendar rows for their cohort: teaching, exams, breaks."""
    clock = w.clock(sid)
    profile = w.profile(sid)
    config = settings(sid, clock, _profile_cohort(profile, today_date()))
    today = config["anchor_date"] + timedelta(days=floor(clock))
    iso = today.isoformat()
    term = (calendar.SPRING if iso < calendar._summer_registration
            else calendar.SUMMER if iso < calendar._autumn_anchor else calendar.AUTUMN)
    rows = [r for r in calendar._term_rows(term) if calendar._row_applies(r, config["cohort"])]
    starts = [r for r in rows if r["kind"] == "term_start"]
    ends = [r for r in rows if r["kind"] == "term_end"]
    if not starts:
        return {"term": term, "label": calendar.TERMS[term]["label"], "today": iso, "term_start": None, "spans": []}
    start = date.fromisoformat(starts[0]["start_date"])

    def wk(d: str) -> int:
        return (date.fromisoformat(d) - start).days // 7 + 1

    spans = []
    if ends:
        spans.append({"kind": "teaching", "label": "Teaching", "start": start.isoformat(), "end": ends[0]["start_date"],
                      "start_week": 1, "end_week": wk(ends[0]["start_date"])})
    for r in rows:
        if r["kind"] in _SPAN_KINDS and r["start_date"] >= start.isoformat():
            spans.append({"kind": _SPAN_KINDS[r["kind"]], "label": r["label"], "start": r["start_date"], "end": r["end_date"],
                          "start_week": wk(r["start_date"]), "end_week": wk(r["end_date"]),
                          "tentative": r["tentative"]})
    last = max((s["end"] for s in spans if s["kind"] != "vacation"), default=start.isoformat())
    return {"term": term, "label": calendar.TERMS[term]["label"], "today": iso, "term_start": start.isoformat(),
            "term_end": ends[0]["start_date"] if ends else None, "week_now": wk(iso), "weeks": wk(last),
            "spans": spans}


def week(w, sid: str, *, at_clock: float | None = None, aligned: bool = True) -> dict:
    current_clock = w.clock(sid)
    clock = current_clock if at_clock is None else at_clock
    profile = w.profile(sid)
    current_date = today_date()
    inferred_date = current_date - timedelta(days=floor(current_clock)) + timedelta(days=floor(clock))
    config = settings(sid, current_clock, _profile_cohort(profile, inferred_date))
    today = config["anchor_date"] + timedelta(days=floor(clock))
    monday = today - timedelta(days=today.weekday()) if aligned else today
    exams = personal_exams(sid)
    schedule_known = config["exam_schedule_known"] and config["exam_schedule_period"] == exam_period(today)
    options = calendar.CalendarOptions(cohort=config["cohort"], exam_schedule_known=config["exam_schedule_known"],
        exam_schedule_period=config["exam_schedule_period"],
        commitments=[calendar.Commitment(id=row["id"], kind="exam", on=row["exam_date"], course_id=row["course_id"])
                     for row in exams])
    spring, autumn = calendar.semester_numbers(today, profile.current_semester, options)
    registered = tuple(profile.registered_courses)
    snapshot = calendar.TermSnapshot(spring, autumn,
        spring_courses=registered if today.month <= 6 else (),
        autumn_courses=registered if today.month >= 7 else ())
    days = calendar.resolve_week(monday, snapshot, options,
                                overrides=_overrides(monday, monday + timedelta(days=6)))
    exam_blocks = build_exam_blocks(snapshot, options, exams)
    current = next(day for day in days if day.on == today)
    reminders = []
    exam_starts = [date.fromisoformat(item.get("on") or item["start"]) for item in current.exam_prep]
    if exam_starts:
        remaining = (min(exam_starts) - today).days
        confirmed = any(item.get("on") == min(exam_starts).isoformat() for item in current.exam_prep)
        noun = "Your exam" if confirmed else "An exam period"
        reminders.append({"kind": "exam", "days_until": remaining,
                          "message": f"{noun} starts in {remaining} day{'s' if remaining != 1 else ''}."})
    if any(day.on.weekday() >= 5 and _heavy_fest(day.to_json()) for day in days):
        reminders.append({"kind": "fest", "message": "A fest is on this weekend, so your plan is lighter."})
    if any(event.get("event") == "next_semester_registration" for event in current.events):
        reminders.append({"kind": "registration", "message": "Registration is due. Check your courses for the next term."})
    serialized_days = [day.to_json() for day in days]
    for row in serialized_days:
        row["ramp"] = ramp_targets(row["on"], exam_blocks)
    return {"today": today.isoformat(), "week_start": monday.isoformat(),
            "study_holidays": config["study_holidays"], "cohort": config["cohort"],
            "days": serialized_days, "exam_blocks": exam_blocks, "reminders": reminders,
            "exam_schedule_known": schedule_known,
            "exams": [{**row, "exam_date": row["exam_date"].isoformat()} for row in exams],
            "slots": personal_slots(sid)}


def personal_exams(sid: str) -> list[dict]:
    from prototype.api import db
    with db.cursor() as cur:
        cur.execute("SELECT id, exam_date, course_id FROM p1_calendar_exams WHERE student_id=%s ORDER BY exam_date, id", (sid,))
        return [dict(row) for row in cur.fetchall()]


EVENING_START = 19 * 60  # evening study windows start at 19:00


def evening_windows(weekly_hours: float, sid: str = "") -> list[dict]:
    """One evening free window per weekday from weekly_hours_available, long enough for the week's minutes with room to
    spare (the day targets still cap what is booked), in 30-minute steps. Ids are hex like a window the student adds."""
    from uuid import NAMESPACE_URL, uuid5

    per_day = max(0.0, weekly_hours) * 60 / 7 * 1.5
    length = int(min(300, max(60, ceil(per_day / 30) * 30)))
    start = min(EVENING_START, 1440 - length)
    return [{"id": uuid5(NAMESPACE_URL, f"funda:{sid}:evening:{d}").hex, "kind": "free", "weekday": d,
             "start_minute": start, "end_minute": start + length, "course_id": None} for d in range(7)]


def seed_evening_windows(sid: str, weekly_hours: float) -> int:
    """At seed or reset, a student with no free window gets evening windows from their weekly hours, so the week can be
    placed. Never touches a student who already has one. Returns how many windows were written."""
    from prototype.api import db
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM p1_calendar_slots WHERE student_id=%s AND kind='free' LIMIT 1", (sid,))
        if cur.fetchone():
            return 0
        rows = evening_windows(weekly_hours, sid)
        cur.executemany("INSERT INTO p1_calendar_slots (student_id, id, kind, weekday, start_minute, end_minute, course_id) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                        [(sid, r["id"], r["kind"], r["weekday"], r["start_minute"], r["end_minute"], None) for r in rows])
        return len(rows)


def allocate_sessions(calendar_week: dict, targets: list[dict], blocks: list[dict],
                      slots: list[dict]) -> dict:
    """Fit intact blocks into student-provided free windows, excluding known classes.

    Slots are recurring local-time minutes from midnight. Class slots use the
    effective timetable weekday, while availability uses the actual weekday.
    A missing free window never becomes an inferred free time. With no class list the free windows are used as given
    (classes_known false).
    """
    if not any(slot["kind"] == "free" for slot in slots):
        return {"status": "availability_needed", "sessions": [], "unscheduled": [b["micro"] for b in blocks],
                "reasons": {b["micro"]: "no free time set yet" for b in blocks}}
    # Without a class list the free windows are taken as given (the student said they are free then); the answer
    # says so, so the screen can ask for classes.
    classes_known = any(slot["kind"] == "class" for slot in slots)
    today = calendar_week.get("today")
    weekdays = {name: index for index, name in enumerate(calendar.WEEKDAYS)}
    windows = []
    for day, target in zip(calendar_week["days"], targets):
        if target["minutes"] <= 0 or day.get("phase") in ("UNKNOWN", "COHORT_UNKNOWN") or day.get("tracks_uncertain"):
            continue
        if today and day["on"] < today:
            continue  # a day already gone takes no new session
        holiday = day.get("holiday")
        if holiday and not calendar_week.get("study_holidays"):
            continue
        actual = date.fromisoformat(day["on"]).weekday()
        effective = weekdays.get(day.get("class_timetable"))
        free = sorted((slot["start_minute"], slot["end_minute"]) for slot in slots
                      if slot["kind"] == "free" and slot["weekday"] == actual)
        classes = sorted((slot["start_minute"], slot["end_minute"]) for slot in slots
                         if slot["kind"] == "class" and slot["weekday"] == effective)
        # Merge overlapping availability first so the same minute cannot be booked twice.
        merged = []
        for start, end in free:
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(end, merged[-1][1])
            else:
                merged.append([start, end])
        for start, end in classes:
            merged = [[a, b] for lo, hi in merged for a, b in
                      ((lo, min(hi, start)), (max(lo, end), hi)) if a < b]
        windows.append({"on": day["on"], "remaining": target["minutes"], "target": target["minutes"], "free": merged})
    largest = max((w["target"] for w in windows), default=0)
    sessions, unscheduled = [], []
    reasons: dict[str, str] = {}
    cursor_day, cursor_minute = 0, 0
    for block_index, block in enumerate(blocks):
        minutes = sum(item["minutes"] for item in block["items"])
        placed = False
        for day_index, window in enumerate(windows):
            if day_index < cursor_day:
                continue
            # a block longer than any whole day's target may take one untouched day on its own
            whole_day = minutes > largest and window["remaining"] == window["target"]
            if minutes > window["remaining"] and not whole_day:
                continue
            for free in window["free"]:
                start = max(free[0], cursor_minute if day_index == cursor_day else 0)
                if free[1] - start >= minutes:
                    free[0] = start + minutes
                    window["remaining"] -= minutes
                    sessions.append({"topic": block["micro"], "on": window["on"],
                                     "start_minute": start, "end_minute": start + minutes})
                    cursor_day, cursor_minute = day_index, start + minutes
                    placed = True
                    break
            if placed:
                break
        if not placed:
            # Later blocks may depend on this one. Keep the verified plan order.
            unscheduled.extend(item["micro"] for item in blocks[block_index:])
            left = sum(max(0, w["remaining"]) for w in windows[cursor_day:])
            reasons[block["micro"]] = (f"no study time left this week ({left} of {minutes} minutes free from today)"
                                       if left < minutes else f"no free window of {minutes} minutes left this week")
            for item in blocks[block_index + 1:]:
                reasons.setdefault(item["micro"], "comes after a block that did not fit, kept in plan order")
            break
    return {"status": "scheduled", "sessions": sessions, "unscheduled": unscheduled, "reasons": reasons,
            "classes_known": classes_known}
