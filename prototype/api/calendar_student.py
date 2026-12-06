"""Map the engine's relative clock onto a calendar without guessing a cohort."""
import logging
import os
from copy import deepcopy
from datetime import date, datetime, timedelta
from math import ceil, floor

from prototype.api import calendar_busy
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
    busy = calendar_busy.busy_days(sid, monday, monday + timedelta(days=6))
    calendar_busy.mark_days(serialized_days, busy)  # a day the student keeps free names itself like a holiday
    return {"today": today.isoformat(), "week_start": monday.isoformat(),
            "study_holidays": config["study_holidays"], "cohort": config["cohort"],
            "days": serialized_days, "exam_blocks": exam_blocks, "reminders": reminders,
            "exam_schedule_known": schedule_known,
            "exams": [{**row, "exam_date": row["exam_date"].isoformat()} for row in exams],
            "slots": personal_slots(sid), "busy": busy}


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


def personal_slots(sid: str) -> list[dict]:
    from prototype.api import db
    with db.cursor() as cur:
        cur.execute("SELECT id, kind, weekday, start_minute, end_minute, course_id FROM p1_calendar_slots "
                    "WHERE student_id=%s ORDER BY weekday, start_minute, id", (sid,))
        return [dict(row) for row in cur.fetchall()]


def copy_calendar(w, source: str, target: str) -> None:
    """Give a simulation copy the same calendar anchor, preferences, and exams."""
    from prototype.api import db
    settings(source, w.clock(source))
    with db.connect(autocommit=False) as conn:
        conn.execute("INSERT INTO p1_calendar_settings "
                     "(student_id, anchor_date, cohort, study_holidays, exam_schedule_known, exam_schedule_period) "
                     "SELECT %s, anchor_date, cohort, study_holidays, exam_schedule_known, exam_schedule_period "
                     "FROM p1_calendar_settings WHERE student_id=%s", (target, source))
        conn.execute("INSERT INTO p1_calendar_exams (student_id, id, exam_date, course_id) "
                     "SELECT %s, id, exam_date, course_id FROM p1_calendar_exams WHERE student_id=%s", (target, source))
        conn.execute("INSERT INTO p1_calendar_slots (student_id, id, kind, weekday, start_minute, end_minute, course_id) "
                     "SELECT %s, id, kind, weekday, start_minute, end_minute, course_id FROM p1_calendar_slots WHERE student_id=%s",
                     (target, source))
        conn.commit()


def exam_period(day: date) -> str:
    """Keep a confirmed exam list scoped to the current half-year."""
    return f"{day.year}-{'spring' if day.month <= 6 else 'autumn'}"


def build_exam_blocks(snapshot, options, personal_exams=()) -> list[dict]:
    """Return known exam windows without inventing personal dates or course assignments."""
    blocks = []
    for row in calendar._institutional_exams(snapshot):
        period = options.exam_schedule_period
        period_matches = period is None or (
            row["start"].startswith(period[:4])
            and ((period.endswith("spring") and row["term"] == calendar.SPRING)
                 or (period.endswith("autumn") and row["term"] == calendar.AUTUMN))
        )
        if options.exam_schedule_known and period_matches:
            continue
        blocks.append({"start": row["start"], "end": row["end"], "kind": row["id"],
                       "source": "institution", "course_ids": []})
    for row in personal_exams:
        on = row["exam_date"].isoformat() if isinstance(row["exam_date"], date) else str(row["exam_date"])
        blocks.append({"start": on, "end": on, "kind": "exam", "source": "personal",
                       "course_ids": [row["course_id"]] if row.get("course_id") else []})
    return sorted(blocks, key=lambda row: (row["start"], row["end"], row["source"]))


def ramp_targets(on: date | str, exam_blocks: list[dict]) -> dict:
    """Compute the proposed goal/course multipliers around the nearest known exam block."""
    target = date.fromisoformat(on) if isinstance(on, str) else on
    before_days = CALENDAR_RULES["exam_ramp_days_before"]
    after_days = CALENDAR_RULES["exam_ramp_days_after"]
    goal_normal = CALENDAR_RULES["goal_multiplier"]["normal"]
    goal_floor = CALENDAR_RULES["goal_multiplier"]["ramp_floor"]
    goal_exam = CALENDAR_RULES["goal_multiplier"]["at_exam"]
    course_normal = CALENDAR_RULES["degree_course_multiplier"]["normal"]
    course_peak = CALENDAR_RULES["degree_course_multiplier"]["ramp_peak"]
    live = []
    candidates = []
    for block in exam_blocks:
        start = date.fromisoformat(block["start"])
        end = date.fromisoformat(block["end"])
        course_ids = block.get("course_ids", [])
        if start <= target <= end:
            live.append((block, course_ids))
            continue
        days_until = (start - target).days
        if 0 < days_until <= before_days:
            progress = (before_days - days_until) / before_days
            candidates.append((days_until, {
                "active": True, "phase": "before", "days_until_exam": days_until, "days_after_exam": 0,
                "goal_multiplier": goal_normal - (goal_normal - goal_floor) * progress,
                "degree_course_multiplier": course_normal + (course_peak - course_normal) * progress,
                "course_ids": course_ids,
            }))
        days_after = (target - end).days
        if 0 < days_after <= after_days:
            progress = days_after / after_days
            candidates.append((days_after, {
                "active": True, "phase": "after", "days_until_exam": 0, "days_after_exam": days_after,
                "goal_multiplier": goal_floor + (goal_normal - goal_floor) * progress,
                "degree_course_multiplier": course_peak - (course_peak - course_normal) * progress,
                "course_ids": course_ids,
            }))
    if live:
        return {"active": True, "phase": "exam", "days_until_exam": 0, "days_after_exam": 0,
                "goal_multiplier": goal_exam, "degree_course_multiplier": course_peak,
                "course_ids": sorted({course for _, ids in live for course in ids})}
    if candidates:
        before = [(days, ramp) for days, ramp in candidates if ramp["phase"] == "before"]
        after = [(days, ramp) for days, ramp in candidates if ramp["phase"] == "after"]
        return {
            "active": True,
            "phase": "before" if before else "after",
            "days_until_exam": min((days for days, _ in before), default=0),
            "days_after_exam": min((days for days, _ in after), default=0),
            "goal_multiplier": min(ramp["goal_multiplier"] for _, ramp in candidates),
            "degree_course_multiplier": max(ramp["degree_course_multiplier"] for _, ramp in candidates),
            "course_ids": sorted({course for _, ramp in candidates for course in ramp["course_ids"]}),
        }
    return {"active": False, "phase": "normal", "days_until_exam": None, "days_after_exam": 0,
            "goal_multiplier": goal_normal, "degree_course_multiplier": course_normal, "course_ids": []}


def _heavy_fest(day: dict) -> bool:
    for event in day.get("events", ()):
        label = f"{event.get('label', '')} {event.get('event', '')}".casefold()
        if event.get("load") == "heavy" and "fest" in label:
            return True
    return False


def _event_weight(load: str | None) -> float:
    key = {"light": "light_event", "medium": "medium_event", "heavy": "heavy_event"}.get(load, "medium_event")
    return CALENDAR_RULES["day_weights"][key]


def _calendar_light_day(day: date, day_rows: list[dict], overrides: list[dict],
                        cancellations: set[date], event_cancellations: set[date]) -> bool:
    holiday = any(row["kind"] == "holiday" and not row["tentative"] for row in day_rows)
    exam = any(row["kind"] in {"exam_quiz", "exam_mid", "exam_end", "exam_makeup"}
               for row in day_rows)
    reduced_event = day not in event_cancellations and any(
        row["kind"] == "event" and _event_weight(row["load"]) < CALENDAR_RULES["day_weights"]["normal"]
        for row in day_rows
    )
    admin_holiday = day not in cancellations and any(
        row["day"] == day and row["kind"] == "holiday" for row in overrides
    )
    admin_event = any(
        row["day"] == day and row["kind"] == "event"
        and _event_weight(row.get("load")) < CALENDAR_RULES["day_weights"]["normal"]
        for row in overrides
    )
    return bool((holiday and day not in cancellations) or exam or reduced_event or admin_holiday or admin_event)


def frozen_days(w, sid: str, first: int, last: int) -> set[int]:
    """Calendar-light days and recorded exams do not break a student's streak."""
    if last < first:
        return set()
    clock = w.clock(sid)
    profile = w.profile(sid)
    inferred_date = today_date()
    config = settings(sid, clock, _profile_cohort(profile, inferred_date))
    anchor = config["anchor_date"]
    start, end = anchor + timedelta(days=first), anchor + timedelta(days=last)
    overrides = _overrides(start, end)
    applicable_overrides = [row for row in overrides if calendar._override_applies(row, config["cohort"])]
    cancellations = {row["day"] for row in applicable_overrides if row["kind"] == "cancel_holiday"}
    event_cancellations = {row["day"] for row in applicable_overrides if row["kind"] == "cancel_event"}
    seed_rows = [row for row in calendar.CALENDAR_ROWS if calendar._row_applies(row, config["cohort"])]
    exams = {row["exam_date"] for row in personal_exams(sid)}
    frozen = set()
    for n in range(first, last + 1):
        day = anchor + timedelta(days=n)
        iso = day.isoformat()
        day_rows = [row for row in seed_rows if row["start_date"] <= iso <= row["end_date"]]
        calendar_light = _calendar_light_day(day, day_rows, applicable_overrides, cancellations, event_cancellations)
        if ((CALENDAR_RULES["light_days_preserve_streak"] and calendar_light) or day in exams):
            frozen.add(n)
    return frozen


def adjust_week(blocks: list[dict], budget: int, calendar_week: dict,
                course_topics: dict[str, set[str]] | None = None,
                revision_blocks: list[dict] | None = None) -> tuple[list[dict], list[str]]:
    """Apply exam stress and the proposed time ramp to the displayed weekly blocks.

    The stored plan remains intact. The calendar view scales the time attached to
    existing blocks, defers new goal topics in stress windows, and prefers degree
    course blocks tied to a recorded exam when one is available.
    """
    today = next((d for d in calendar_week["days"] if d["on"] == calendar_week["today"]), None)
    exam_week = any(day["phase"] == "EXAM_WINDOW" for day in calendar_week["days"])
    fest_week = any(_heavy_fest(day) for day in calendar_week["days"])
    if not today:
        return list(blocks), []
    fallback_blocks = calendar_week.get("exam_blocks", ())
    if not fallback_blocks:
        fallback_blocks = [
            {"start": item.get("on") or item["start"], "end": item.get("end") or item.get("on") or item["start"],
             "course_ids": [item["course_id"]] if item.get("course_id") else []}
            for item in today.get("exam_prep", ())
        ]
    ramp = today.get("ramp") or ramp_targets(today["on"], fallback_blocks)
    in_exam = exam_week or today["phase"] == "EXAM_WINDOW"
    stress_window = in_exam or fest_week
    if not stress_window and not ramp["active"]:
        return list(blocks), []
    original_blocks = blocks
    if stress_window:
        # New course lessons are not revision. Only use checks generated from
        # topics for which the student already has evidence.
        blocks = revision_blocks or []
    exam_courses = {
        assessment["course_id"] for day in calendar_week["days"]
        for assessment in day.get("assessments", [])
        if assessment.get("course_id") and assessment.get("kind") in ("exam", "exam_window")
    }
    exam_courses.update(ramp.get("course_ids", ()))
    relevant = set().union(*(course_topics.get(course, set()) for course in exam_courses)) if course_topics else set()
    goal_blocks = [block for block in blocks if block.get("reason") == "GOAL_PATH" or block.get("goal_topic")]
    goal_baseline = sum(_block_minutes(block) for block in goal_blocks)
    goal_multiplier = ramp["goal_multiplier"]
    degree_multiplier = ramp["degree_course_multiplier"]
    if stress_window and CALENDAR_RULES["new_goal_topics_in_stress"] is False:
        goal_multiplier = CALENDAR_RULES["goal_multiplier"]["at_exam"]
    limit = max(0, int(budget * CALENDAR_RULES["day_weights"]["exam_window"])) if in_exam else max(0, budget)
    candidates = []
    for index, block in enumerate(blocks):
        degree = block.get("reason") in ("COURSE_PATH", "BRIDGE_VERIFY") or bool(block.get("course"))
        goal = block.get("reason") == "GOAL_PATH" or bool(block.get("goal_topic"))
        if in_exam and not degree:
            continue
        if not in_exam and fest_week and goal:
            continue
        block_course = block.get("course")
        matches_exam = not exam_courses or block_course in exam_courses or block.get("micro") in relevant
        if exam_courses and degree and not matches_exam:
            continue
        multiplier = degree_multiplier if degree else goal_multiplier if goal else 1.0
        scaled = _scale_block(block, multiplier)
        minutes = _block_minutes(scaled)
        if goal and goal_baseline and minutes > ceil(goal_baseline * goal_multiplier):
            continue
        priority = 0 if degree and matches_exam else 1 if degree else 2 if not goal else 3
        candidates.append((priority, index, scaled, minutes, goal, degree))
    candidates.sort(key=lambda row: (row[0], row[1]))
    selected, selected_ids, used, goal_used = [], set(), 0, 0
    goal_limit = ceil(goal_baseline * goal_multiplier)
    for _, _, block, minutes, goal, _ in candidates:
        if used + minutes > limit:
            continue
        if goal and goal_used + minutes > goal_limit:
            continue
        selected.append(block)
        selected_ids.add(block.get("micro"))
        used += minutes
        if goal:
            goal_used += minutes
    if not selected and original_blocks and budget > 0:
        # D08: never an empty Today in an exam or fest week. A new student has no revision blocks yet (and often no
        # known exam schedule, so the institute's default window applies): keep a light week of the planned blocks,
        # course blocks first in plan order, up to the exam-window share of the budget, and at least one block
        light = max(0, int(budget * CALENDAR_RULES["day_weights"]["exam_window"]))
        ordered = sorted(enumerate(original_blocks), key=lambda row: (
            0 if row[1].get("reason") in ("COURSE_PATH", "BRIDGE_VERIFY") or row[1].get("course") else 1, row[0]))
        for _, block in ordered:
            minutes = _block_minutes(block)
            if selected and used + minutes > light:
                continue
            selected.append(block)
            selected_ids.add(block.get("micro"))
            used += minutes
    deferred = [block.get("micro") for block in original_blocks if block.get("micro") not in selected_ids]
    return selected, deferred


def _block_minutes(block: dict) -> int:
    return sum(item["minutes"] for item in block.get("items", ()))


def _scale_block(block: dict, multiplier: float) -> dict:
    if multiplier == 1.0:
        return block
    scaled = deepcopy(block)
    for item in scaled.get("items", ()):
        item["minutes"] = max(1, ceil(item["minutes"] * multiplier)) if item["minutes"] else 0
    return scaled


def day_budgets(calendar_week: dict, weekly_budget: int) -> list[dict]:
    """Build calendar-weighted daily offers and attach each date's exam ramp target."""
    days = calendar_week["days"]
    rules = CALENDAR_RULES
    weights = rules["day_weights"]
    base = max(0, weekly_budget) / rules["class_load"]["days_per_week"]
    out = []
    for day in days:
        weight = weights["normal"]
        reasons = []
        holiday = day.get("holiday")
        if day.get("phase") == "MIDSEM_BREAK":
            weight = weights["midsemester_break"]
            reasons.append("mid-semester break")
        elif day.get("phase") == "VACATION_BREAK" or day.get("vacation"):
            weight = weights["vacation"]
            reasons.append("vacation offer")
        if holiday:
            holiday_weight = (weights["holiday_opt_in"] if calendar_week.get("study_holidays")
                              else weights["holiday"])
            weight = min(weight, holiday_weight)
            reasons.append("holiday study opted in" if calendar_week.get("study_holidays")
                           else "optional holiday offer")
        if day["phase"] == "EXAM_WINDOW":
            weight = min(weight, weights["exam_window"])
            reasons.append("exam period")
        elif any(item.get("kind") == "exam" for item in day.get("assessments", [])):
            weight = min(weight, weights["exam_day"])
            reasons.append("personal exam")
        campus = [event for event in day.get("events", []) if event.get("event") == "Campus event"]
        if campus:
            event_weight = min(_event_weight(event.get("load")) for event in campus)
            weight = min(weight, event_weight)
            reasons.append("campus event")
        weekday_names = {name: i for i, name in enumerate(calendar.WEEKDAYS)}
        effective_day = weekday_names.get(day.get("class_timetable"))
        classes = [(slot["start_minute"], slot["end_minute"]) for slot in calendar_week.get("slots", [])
                   if slot["kind"] == "class" and slot["weekday"] == effective_day]
        if classes:
            merged = []
            for start, end in sorted(classes):
                if merged and start <= merged[-1][1]:
                    merged[-1][1] = max(end, merged[-1][1])
                else:
                    merged.append([start, end])
            class_minutes = sum(end - start for start, end in merged)
            class_weight = max(
                rules["class_load"]["minimum_weight"],
                weights["normal"] - max(0, class_minutes - rules["class_load"]["reference_minutes"])
                / rules["class_load"]["minutes_per_weight_loss"],
            )
            weight = min(weight, class_weight)
            if class_minutes > rules["class_load"]["reference_minutes"]:
                reasons.append("class load")
        ramp = day.get("ramp") or ramp_targets(day["on"], calendar_week.get("exam_blocks", ()))
        if (calendar_week.get("exam_schedule_known") and ramp["phase"] == "before"
                and ramp.get("course_ids")):
            weight = min(weight, ramp["goal_multiplier"])
            reasons.append("personal exam preparation")
        is_exam_window = day["phase"] == "EXAM_WINDOW"
        out.append({"on": day["on"], "weight": weight, "minutes": int(base * weight), "reasons": reasons,
                    "ramp": ramp, "stress": is_exam_window or _heavy_fest(day),
                    "minimum_revision_share": rules["exam_revision_share"] if is_exam_window else None})
    # Cap a weekend containing a heavy fest against the same dates at normal weight.
    weekends = {}
    for index, (day, target) in enumerate(zip(days, out)):
        date_value = date.fromisoformat(day["on"])
        if date_value.weekday() not in (5, 6):
            continue
        key = date_value.isocalendar()[:2]
        weekends.setdefault(key, []).append((index, day, target))
    for items in weekends.values():
        if not any(_heavy_fest(day) for _, day, _ in items):
            continue
        cap = int(base * len(items) * rules["fest_weekend_max_share"])
        total = sum(target["minutes"] for _, _, target in items)
        if total > cap:
            scale = cap / total if total else 0
            for _, _, target in items:
                target["minutes"] = int(target["minutes"] * scale)
                target["reasons"].append("fest weekend cap")
    return calendar_busy.reflow(calendar_week, out)  # the student's own busy days (calendar_busy)


def allocate_sessions(calendar_week: dict, targets: list[dict], blocks: list[dict],
                      slots: list[dict], *, rolling: bool = False) -> dict:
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
        protected = (target.get("weight", 1.0) < 1.0 or bool(target.get("busy"))
                     or "fest weekend cap" in target.get("reasons", ()))
        windows.append({"on": day["on"], "remaining": target["minutes"], "target": target["minutes"], "free": merged,
                        "ordinary": target.get("weight") == 1.0 and not protected, "protected": protected})
    # When planning midweek, spread the selected work over the days still ahead.
    # Reduced-load and explicitly busy days retain their caps. Actual free windows
    # and classes still decide whether any of this work can be placed.
    redistribute = rolling or bool(today and any(day["on"] < today for day in calendar_week["days"]))
    if redistribute:
        ordinary = [w for w in windows if w["ordinary"] and w["free"]]
        selected = sum(sum(item["minutes"] for item in block["items"]) for block in blocks)
        extra = max(0, selected - sum(w["target"] for w in windows))
        if ordinary:
            share, remainder = divmod(extra, len(ordinary))
            for index, window in enumerate(ordinary):
                add = share + (index < remainder)
                window["target"] += add
                window["remaining"] += add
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
            whole_day = (not window["protected"] and minutes > largest
                         and window["remaining"] == window["target"])
            if minutes <= window["remaining"] or whole_day:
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
            # Carry unused ordinary-day allowance forward when intact blocks do
            # not divide evenly across days; never relax a protected day's cap.
            if redistribute and window["ordinary"] and window["remaining"] > 0:
                following = next((w for w in windows[day_index + 1:] if w["ordinary"] and w["free"]), None)
                if following is not None:
                    following["remaining"] += window["remaining"]
                    following["target"] += window["remaining"]
                    window["remaining"] = 0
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
