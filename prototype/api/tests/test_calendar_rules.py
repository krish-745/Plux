"""Pure planner checks for the complete Autumn 2026 calendar range."""

from datetime import date, timedelta

import pytest

from prototype.api import calendar_research as calendar
from prototype.api import calendar_student
from prototype.api.calendar_rules import CALENDAR_RULES


SEMESTER_START = date(2026, 7, 24)
SEMESTER_END = date(2027, 1, 1)
SNAPSHOT = calendar.TermSnapshot(4, 5, autumn_courses=("C1", "C2"))


def _week(on, *, cohort="other", personal_exams=(), schedule_known=False, study_holidays=False):
    target = date.fromisoformat(on) if isinstance(on, str) else on
    commitments = [
        calendar.Commitment(id=f"personal-{index}", kind="exam", on=exam_on, course_id=course)
        for index, (exam_on, course) in enumerate(personal_exams)
    ]
    options = calendar.CalendarOptions(
        cohort=cohort,
        exam_schedule_known=schedule_known,
        exam_schedule_period="2026-autumn" if schedule_known else None,
        commitments=commitments,
    )
    monday = target - timedelta(days=target.weekday())
    days = calendar.resolve_week(monday, SNAPSHOT, options)
    exams = [{"exam_date": exam_on, "course_id": course} for exam_on, course in personal_exams]
    exam_blocks = calendar_student.build_exam_blocks(SNAPSHOT, options, exams)
    rows = [day.to_json() for day in days]
    for row in rows:
        row["ramp"] = calendar_student.ramp_targets(row["on"], exam_blocks)
    return {
        "today": target.isoformat(),
        "week_start": monday.isoformat(),
        "days": rows,
        "exam_blocks": exam_blocks,
        "study_holidays": study_holidays,
        "exam_schedule_known": schedule_known,
        "slots": [],
    }


def _one_day_week(day, *, study_holidays=False):
    return {"today": day["on"], "days": [day], "study_holidays": study_holidays, "slots": []}


def _class_blocks():
    return [
        {"micro": "goal-new", "reason": "GOAL_PATH", "items": [{"minutes": 30}]},
        {"micro": "course-c1", "reason": "COURSE_PATH", "course": "C1", "items": [{"minutes": 30}]},
        {"micro": "course-c2", "reason": "COURSE_PATH", "course": "C2", "items": [{"minutes": 30}]},
    ]


def _revision_blocks():
    return [{"micro": f"course-{course.lower()}", "reason": "BRIDGE_VERIFY", "course": course,
             "items": [{"minutes": 20, "activity": "quiz_item"}]} for course in ("C1", "C2")]


def test_world_builds_revision_only_for_topics_with_prior_evidence(monkeypatch):
    from types import SimpleNamespace
    from experiments.prototype_1_3 import micro
    from prototype.api.engine import World

    monkeypatch.setattr(micro, "bridge", lambda topic, kg, state, fresh: {
        "micro": topic, "reason": "BRIDGE_VERIFY", "items": [{"minutes": 10, "activity": "quiz_item"}]})
    world = SimpleNamespace(
        kg=SimpleNamespace(courses={"C1": SimpleNamespace(teaches=["seen", "new"])}),
        profile=lambda sid: SimpleNamespace(registered_courses=["C1"]),
        states=lambda sid: {
            "seen": SimpleNamespace(assessments_taken=1, proficiency_demonstrated=False),
            "new": SimpleNamespace(assessments_taken=0, proficiency_demonstrated=False),
        },
    )
    context = {"today": "2026-11-24", "days": [{"on": "2026-11-24", "phase": "EXAM_WINDOW"}]}
    plan, _ = World.calendar_blocks(world, "student", {"budget": 100, "blocks": _class_blocks()}, context)
    assert [block["micro"] for block in plan] == ["seen"]
    assert plan[0]["reason"] == "BRIDGE_VERIFY" and plan[0]["course"] == "C1"


def test_autumn_calendar_rules_cover_every_day_and_keep_source_facts():
    by_monday = {}
    for cohort in ("other", "first_year"):
        current = SEMESTER_START
        while current <= SEMESTER_END:
            monday = current - timedelta(days=current.weekday())
            by_monday[(cohort, monday)] = _week(monday, cohort=cohort)
            current += timedelta(days=1)

    expected_days = (SEMESTER_END - SEMESTER_START).days + 1
    seen = {on: 0 for on in (SEMESTER_START + timedelta(days=n) for n in range(expected_days))}
    for cohort in ("other", "first_year"):
        current = SEMESTER_START
        while current <= SEMESTER_END:
            context = by_monday[(cohort, current - timedelta(days=current.weekday()))]
            day = next(row for row in context["days"] if row["on"] == current.isoformat())
            target = calendar_student.day_budgets(context, 700)[current.weekday()]
            assert isinstance(day["calendar_type"], str) and target["weight"] >= 0
            if cohort == "other":
                seen[current] += 1
            if (current.weekday() < 5 and day["events"] and not day["holiday"]
                    and day["phase"] in ("NORMAL_TERM", "PRE_EXAM_WEEK", "SUMMER_TERM")
                    and not day["non_teaching_reason"]):
                assert day["class_timetable"] is not None
            current += timedelta(days=1)
    assert set(seen.values()) == {1}

    swaps = [row for row in calendar.CALENDAR_ROWS if row["kind"] == "swap"
             and SEMESTER_START.isoformat() <= row["start_date"] <= SEMESTER_END.isoformat()]
    for row in swaps:
        on = date.fromisoformat(row["start_date"])
        monday = on - timedelta(days=on.weekday())
        cohorts = ("first_year", "other") if row["applies_to"] == "all" else (
            "first_year" if row["applies_to"] == "ug_2026_intake" else "other",
        )
        for cohort in cohorts:
            context = by_monday[(cohort, monday)]
            day = next(item for item in context["days"] if item["on"] == on.isoformat())
            assert day["class_timetable"] == calendar.WEEKDAYS[row["swap_weekday"]]

    confirmed_holidays = []
    exam_days = []
    fest_weekends = []
    mondays = sorted({monday for _, monday in by_monday})
    for monday in mondays:
        context = by_monday[("other", monday)]
        targets = calendar_student.day_budgets(context, 700)
        weekend = [(day, target) for day, target in zip(context["days"], targets)
                   if date.fromisoformat(day["on"]).weekday() in (5, 6)
                   and SEMESTER_START <= date.fromisoformat(day["on"]) <= SEMESTER_END]
        if any(target["stress"] and any(event.get("load") == "heavy"
               and "fest" in f"{event.get('label', '')} {event.get('event', '')}".casefold()
               for event in day["events"]) for day, target in weekend):
            fest_weekends.append(sum(target["minutes"] for _, target in weekend))
            assert sum(target["minutes"] for _, target in weekend) <= int(100 * 2 * CALENDAR_RULES["fest_weekend_max_share"])
        for day in context["days"]:
            on = date.fromisoformat(day["on"])
            if not SEMESTER_START <= on <= SEMESTER_END:
                continue
            if day["holiday"]:
                confirmed_holidays.append((context, day))
            if day["phase"] == "EXAM_WINDOW":
                exam_days.append(on)
    assert confirmed_holidays and exam_days and fest_weekends

    for context, day in confirmed_holidays:
        one_day = _one_day_week(day)
        targets = calendar_student.day_budgets(one_day, 700)
        weekday = date.fromisoformat(day["on"]).weekday()
        slots = [
            {"kind": "free", "weekday": weekday, "start_minute": 600, "end_minute": 660},
            {"kind": "class", "weekday": 0, "start_minute": 700, "end_minute": 760},
        ]
        schedule = calendar_student.allocate_sessions(
            one_day, targets, [{"micro": "course", "items": [{"minutes": 20}]}], slots
        )
        assert all(session["on"] != day["on"] for session in schedule["sessions"])

    opt_day = next(day for _, day in confirmed_holidays if day["phase"] != "EXAM_WINDOW")
    opt_week = _one_day_week(opt_day, study_holidays=True)
    opt_target = calendar_student.day_budgets(opt_week, 700)[0]
    assert opt_target["weight"] == CALENDAR_RULES["day_weights"]["holiday_opt_in"]
    opt_weekday = date.fromisoformat(opt_day["on"]).weekday()
    opt_schedule = calendar_student.allocate_sessions(opt_week, [opt_target],
        [{"micro": "course", "items": [{"minutes": 20}]}], [
            {"kind": "free", "weekday": opt_weekday, "start_minute": 600, "end_minute": 660},
            {"kind": "class", "weekday": 0, "start_minute": 700, "end_minute": 760},
        ])
    assert opt_schedule["sessions"] and opt_schedule["sessions"][0]["on"] == opt_day["on"]

    for on in exam_days:
        context = _week(on)
        selected, _ = calendar_student.adjust_week(_class_blocks(), 210, context, revision_blocks=_revision_blocks())
        total = sum(sum(item["minutes"] for item in block["items"]) for block in selected)
        revised = sum(sum(item["minutes"] for item in block["items"]) for block in selected
                      if block.get("reason") == "BRIDGE_VERIFY")
        assert "goal-new" not in {block["micro"] for block in selected}
        assert total and revised / total >= CALENDAR_RULES["exam_revision_share"]
        # D08: a new student (no revision blocks yet) still gets something on an exam-window day
        fresh, _ = calendar_student.adjust_week(_class_blocks(), 210, context, revision_blocks=[])
        assert fresh  # D08: a light week of planned blocks, never empty and never past the exam-window share
        assert sum(calendar_student._block_minutes(block) for block in fresh) <= max(
            int(210 * calendar_student.CALENDAR_RULES["day_weights"]["exam_window"]),
            min(calendar_student._block_minutes(block) for block in _class_blocks()))


def test_every_exam_block_has_a_preparation_and_recovery_ramp():
    options = calendar.CalendarOptions(cohort="other")
    blocks = calendar_student.build_exam_blocks(SNAPSHOT, options)
    assert len(blocks) >= 4  # mid-semester, make-up, end-semester and make-up windows
    before_days = CALENDAR_RULES["exam_ramp_days_before"]
    after_days = CALENDAR_RULES["exam_ramp_days_after"]
    for block in blocks:
        start = date.fromisoformat(block["start"])
        end = date.fromisoformat(block["end"])
        for offset in range(before_days, 0, -1):
            ramp = calendar_student.ramp_targets(start - timedelta(days=offset), blocks)
            assert ramp["active"]
            assert ramp["goal_multiplier"] <= CALENDAR_RULES["goal_multiplier"]["normal"]
            assert ramp["degree_course_multiplier"] >= CALENDAR_RULES["degree_course_multiplier"]["normal"]
        for offset in range(1, after_days + 1):
            ramp = calendar_student.ramp_targets(end + timedelta(days=offset), blocks)
            assert ramp["active"]


def test_ramp_targets_reach_the_proposed_endpoints_without_overlapping_windows():
    block = [{"start": "2026-10-20", "end": "2026-10-22", "course_ids": []}]
    start = date.fromisoformat(block[0]["start"])
    end = date.fromisoformat(block[0]["end"])
    before = calendar_student.ramp_targets(start - timedelta(days=10), block)
    near = calendar_student.ramp_targets(start - timedelta(days=1), block)
    during = calendar_student.ramp_targets(start, block)
    after_one = calendar_student.ramp_targets(end + timedelta(days=1), block)
    after_three = calendar_student.ramp_targets(end + timedelta(days=3), block)
    assert before["goal_multiplier"] == 1.0 and before["degree_course_multiplier"] == 1.0
    assert near["goal_multiplier"] == pytest.approx(0.55)
    assert near["degree_course_multiplier"] == pytest.approx(1.45)
    assert during["goal_multiplier"] == 0.0 and during["degree_course_multiplier"] == 1.5
    assert after_one["goal_multiplier"] == pytest.approx(2 / 3)
    assert after_one["degree_course_multiplier"] == pytest.approx(4 / 3)
    assert after_three["goal_multiplier"] == 1.0 and after_three["degree_course_multiplier"] == 1.0


def test_calendar_light_days_preserve_streaks_and_event_cancellations_apply():
    on = date(2026, 10, 10)
    event = {"kind": "event", "load": "heavy", "tentative": True}
    assert calendar_student._calendar_light_day(on, [event], [], set(), set())
    assert not calendar_student._calendar_light_day(on, [event], [], set(), {on})
    assert not calendar_student._calendar_light_day(on, [{"kind": "holiday", "tentative": True}], [], set(), set())
    assert calendar_student._calendar_light_day(on, [{"kind": "exam_makeup", "tentative": False}], [], set(), set())


def test_personal_exam_dates_change_course_plan_within_the_same_week():
    monday = date(2026, 10, 12)
    first = _week(monday, personal_exams=[(date(2026, 10, 14), "C1")], schedule_known=True)
    second = _week(monday, personal_exams=[(date(2026, 10, 16), "C2")], schedule_known=True)
    first_plan, _ = calendar_student.adjust_week(_class_blocks(), 210, first, revision_blocks=_revision_blocks())
    second_plan, _ = calendar_student.adjust_week(_class_blocks(), 210, second, revision_blocks=_revision_blocks())
    first_courses = {block.get("course") for block in first_plan if block.get("course")}
    second_courses = {block.get("course") for block in second_plan if block.get("course")}
    assert first_courses == {"C1"}
    assert second_courses == {"C2"}
    first_ramp = next(day["ramp"] for day in first["days"] if day["on"] == monday.isoformat())
    second_ramp = next(day["ramp"] for day in second["days"] if day["on"] == monday.isoformat())
    assert first_ramp["goal_multiplier"] != second_ramp["goal_multiplier"]
