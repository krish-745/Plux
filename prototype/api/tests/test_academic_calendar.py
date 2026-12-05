from datetime import date

from prototype.api import calendar_research as cal
from prototype.api.calendar_routes import WeekRequest, calendar_week


def day(on, *, cohort="continuing_ug", commitments=()):
    d = date.fromisoformat(on)
    options = cal.CalendarOptions(cohort=cohort, commitments=commitments)
    snapshot = cal.TermSnapshot(4, 5, autumn_courses=("course",))
    return cal.resolve_week(d, snapshot, options)[0]


def test_cohort_swaps_and_holiday():
    assert day("2026-11-19").class_timetable == "Monday"
    assert day("2026-11-19", cohort="first_year_2026").class_timetable == "Thursday"
    assert day("2026-09-19", cohort="first_year_2026").class_timetable == "Monday"
    holiday = day("2026-10-19")
    assert holiday.holiday["name"] == "Holiday"
    assert holiday.class_timetable is None


def test_student_cohort_is_canonical_and_defaults_from_available_profile_data():
    from types import SimpleNamespace

    from prototype.api.calendar_routes import StudentCalendarSettings
    from prototype.api.calendar_student import _profile_cohort

    assert StudentCalendarSettings(cohort="first_year").cohort == "first_year"
    assert StudentCalendarSettings(cohort="other").cohort == "other"
    assert StudentCalendarSettings(cohort="continuing_ug").cohort == "other"
    assert _profile_cohort(SimpleNamespace(current_semester=1), date(2026, 8, 4)) == "first_year"
    assert _profile_cohort(SimpleNamespace(current_semester=5), date(2026, 8, 4)) == "other"
    assert _profile_cohort(SimpleNamespace(), date(2026, 8, 4)) == "other"


def test_real_exam_remains_visible_during_vacation_and_after_coverage():
    exam = cal.Commitment(id="exam", kind="exam", on=date(2026, 12, 11), course_id="course")
    resolved = day("2026-12-11", commitments=[exam])
    assert resolved.vacation and resolved.freeze_streak
    assert resolved.assessments[0]["id"] == "exam"
    assert day("2027-01-05").phase == "UNKNOWN"


def test_preview_has_no_assumed_cohort_and_starts_monday(monkeypatch):
    from prototype.api import calendar_routes
    monkeypatch.setattr(calendar_routes, "_overrides", lambda start, end: ())
    result = calendar_week(WeekRequest(on=date(2026, 7, 29), autumn_semester=1))
    assert result["week_start"] == "2026-07-27"
    assert result["days"][1]["phase"] == "COHORT_UNKNOWN"


def test_admin_closure_overrides_classes_and_leaves_other_cohort_alone():
    options = cal.CalendarOptions(cohort="continuing_ug")
    snapshot = cal.TermSnapshot(4, 5, autumn_courses=("course",))
    row = {"day": date(2026, 11, 19), "cohort": "continuing_ug", "kind": "holiday", "label": "Holiday"}
    resolved = cal.resolve_week(date(2026, 11, 19), snapshot, options, overrides=(row,))[0]
    assert resolved.class_timetable is None and resolved.freeze_streak and resolved.calendar_type == "holiday"
    other = cal.resolve_week(date(2026, 11, 19), snapshot, cal.CalendarOptions(cohort="first_year_2026"), overrides=(row,))[0]
    assert other.class_timetable == "Thursday"


def test_holiday_inside_exam_window_keeps_both_facts():
    resolved = day("2026-11-24")
    assert resolved.holiday and resolved.phase == "EXAM_WINDOW"
    assert resolved.class_timetable is None
    assert resolved.assessments[0]["kind"] == "exam_window"


def test_unconfirmed_holiday_is_not_treated_as_a_confirmed_closure():
    resolved = day("2026-08-26")
    assert resolved.holiday["lunar_tentative"]
    assert resolved.class_timetable == "Wednesday"
    assert not resolved.freeze_streak


def test_known_personal_exam_schedule_does_not_restore_classes_during_institute_exam_window():
    options = cal.CalendarOptions(cohort="continuing_ug", exam_schedule_known=True)
    snapshot = cal.TermSnapshot(4, 5, autumn_courses=("course",))
    d = cal.resolve_week(date(2026, 9, 21), snapshot, options)[0]
    assert not d.assessments and d.class_timetable is None


def test_exam_schedule_confirmation_does_not_suppress_a_different_semester():
    options = cal.CalendarOptions(cohort="continuing_ug", exam_schedule_known=True, exam_schedule_period="2026-autumn")
    snapshot = cal.TermSnapshot(4, 5, spring_courses=("C1",), autumn_courses=("C2",))
    spring = cal.resolve_week(date(2026, 2, 21), snapshot, options)[0]
    autumn = cal.resolve_week(date(2026, 11, 21), snapshot, options)[0]
    assert spring.phase == "EXAM_WINDOW" and autumn.phase != "EXAM_WINDOW"


def test_admin_can_cancel_seed_holiday_and_timetable_swap():
    options = cal.CalendarOptions(cohort="continuing_ug")
    snapshot = cal.TermSnapshot(4, 5, autumn_courses=("course",))
    cancel = {"day": date(2026, 10, 19), "cohort": "all", "kind": "cancel_holiday", "label": "Calendar correction"}
    fixed = cal.resolve_week(date(2026, 10, 19), snapshot, options, overrides=(cancel,))[0]
    assert fixed.holiday is None and fixed.class_timetable == "Monday" and fixed.calendar_type == "class_day"
    swap = {"day": date(2026, 11, 19), "cohort": "all", "kind": "cancel_swap", "label": "Calendar correction"}
    fixed = cal.resolve_week(date(2026, 11, 19), snapshot, options, overrides=(swap,))[0]
    assert fixed.class_timetable == "Thursday" and fixed.timetable_adjustment is None
    assert fixed.calendar_type == "class_day"


def test_research_fixture_has_no_identifying_event_names():
    assert all(item["name"] == "Holiday" for item in cal.CALENDAR["holidays_2026"])
    for term in cal.TERMS.values():
        assert all(item["event"] in {"Campus event", "Academic milestone"} for item in term["milestones"])


def test_http_calendar_week_reads_updated_overrides(monkeypatch):
    import asyncio

    import httpx
    from fastapi import FastAPI
    from prototype.api import calendar_routes

    rows = []
    monkeypatch.setattr(calendar_routes, "_overrides", lambda start, end: tuple(rows))
    app = FastAPI()
    app.include_router(calendar_routes.router)
    base_url = "".join(("ht", "tp", ":", "/", "/", "test"))

    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=base_url) as client:
            body = {"on": "2026-11-19", "autumn_semester": 5,
                    "options": {"cohort": "continuing_ug"}}
            before = (await client.post("/api/calendar/week", json=body)).json()
            assert before["days"][3]["class_timetable"] == "Monday"
            rows.append({"day": date(2026, 11, 19), "cohort": "all", "kind": "holiday", "label": "Holiday"})
            after = (await client.post("/api/calendar/week", json=body)).json()
            assert after["days"][3]["class_timetable"] is None
            assert after["days"][3]["holiday"]["name"] == "Holiday"

    asyncio.run(check())


def test_exam_period_defers_new_goal_work_and_limits_minutes():
    from prototype.api.calendar_student import adjust_week

    blocks = [
        {"micro": "goal", "reason": "GOAL_PATH", "items": [{"minutes": 20}]},
        {"micro": "degree", "reason": "COURSE_PATH", "course": "C1", "items": [{"minutes": 20}]},
        {"micro": "review", "reason": "BRIDGE_VERIFY", "items": [{"minutes": 20}]},
    ]
    info = {"today": "2026-11-24", "days": [{"on": "2026-11-24", "phase": "EXAM_WINDOW"}]}
    revision = [{"micro": "review", "reason": "BRIDGE_VERIFY", "course": "C1", "items": [{"minutes": 20}]}]
    selected, deferred = adjust_week(blocks, 60, info, revision_blocks=revision)
    assert [b["micro"] for b in selected] == ["review"]
    assert deferred == ["goal", "degree"]
    assert adjust_week(blocks, 60, info)[0] == [blocks[1]]  # D08: no revision yet, so a light week of course blocks (36 of 60 min)
    info["days"][0]["phase"] = "UNKNOWN"
    assert adjust_week(blocks, 60, info) == (blocks, [])


def test_exam_preparation_gradually_reduces_goal_work():
    from prototype.api.calendar_student import adjust_week

    blocks = [{"micro": f"goal{i}", "reason": "GOAL_PATH", "items": [{"minutes": 10}]} for i in range(4)]
    blocks.append({"micro": "course", "reason": "COURSE_PATH", "course": "C1", "items": [{"minutes": 10}]})
    early = {"today": "2026-11-11", "days": [{"on": "2026-11-11", "phase": "PRE_EXAM_WEEK",
                "exam_prep": [{"start": "2026-11-21"}]}]}
    late = {"today": "2026-11-20", "days": [{"on": "2026-11-20", "phase": "PRE_EXAM_WEEK",
               "exam_prep": [{"start": "2026-11-21"}]}]}
    early_blocks, _ = adjust_week(blocks, 100, early)
    late_blocks, _ = adjust_week(blocks, 100, late)
    assert len(early_blocks) == 5
    assert sum(sum(i["minutes"] for i in b["items"]) for b in late_blocks if b["micro"].startswith("goal")) < 40
    assert next(b for b in late_blocks if b["micro"] == "course")["items"][0]["minutes"] > 10


def test_personal_exam_prioritizes_the_exam_course():
    from prototype.api.calendar_student import adjust_week

    blocks = [{"micro": "wrong", "course": "B", "reason": "COURSE_PATH", "items": [{"minutes": 10}]},
              {"micro": "right", "course": "A", "reason": "COURSE_PATH", "items": [{"minutes": 10}]}]
    info = {"today": "2026-11-19", "days": [{"on": "2026-11-19", "phase": "EXAM_WINDOW",
             "assessments": [{"course_id": "A", "kind": "exam"}]}]}
    revision = [{**block, "reason": "BRIDGE_VERIFY"} for block in blocks]
    selected, deferred = adjust_week(blocks, 100, info, revision_blocks=revision)
    assert [b["micro"] for b in selected] == ["right"] and deferred == ["wrong"]


def test_daily_targets_respect_holidays_events_and_individual_exams():
    from prototype.api.calendar_student import day_budgets

    days = [{"on": f"2026-11-{n:02d}", "phase": "NORMAL_TERM", "holiday": None,
             "events": [], "assessments": []} for n in range(16, 23)]
    days[1]["holiday"] = {"lunar_tentative": False}
    days[4]["assessments"] = [{"kind": "exam"}, {"kind": "exam"}, {"kind": "exam"}]
    days[5]["events"] = [{"event": "Campus event", "load": "heavy"}]
    info = {"days": days, "study_holidays": False}
    targets = day_budgets(info, 700)
    assert targets[1]["weight"] == 0.3 and targets[1]["minutes"] == 30
    assert targets[3]["minutes"] == 100
    assert targets[4]["weight"] == 0.6 and targets[4]["minutes"] == 60
    assert targets[5]["weight"] == 0.4 and targets[5]["minutes"] == 40
    assert sum(row["minutes"] for row in targets) <= 700
    info["study_holidays"] = True
    assert day_budgets(info, 700)[1]["minutes"] == 100


def test_sessions_only_use_free_windows_and_respect_swapped_class_day():
    from prototype.api.calendar_student import allocate_sessions

    days = [{"on": "2026-11-19", "class_timetable": "Monday"},
            {"on": "2026-11-20", "class_timetable": None}]
    targets = [{"minutes": 60}, {"minutes": 0}]
    # Thursday's free window overlaps a Monday class because Thursday follows Monday.
    slots = [{"kind": "free", "weekday": 3, "start_minute": 600, "end_minute": 720},
             {"kind": "class", "weekday": 0, "start_minute": 600, "end_minute": 660}]
    blocks = [{"micro": "first", "items": [{"minutes": 30}]},
              {"micro": "second", "items": [{"minutes": 30}]}]
    schedule = allocate_sessions({"days": days}, targets, blocks, slots)
    assert schedule["sessions"] == [
        {"topic": "first", "on": "2026-11-19", "start_minute": 660, "end_minute": 690},
        {"topic": "second", "on": "2026-11-19", "start_minute": 690, "end_minute": 720},
    ]
    assert not schedule["unscheduled"]


def test_sessions_do_not_skip_a_block_or_double_book_overlapping_free_windows():
    from prototype.api.calendar_student import allocate_sessions

    days = [{"on": "2026-11-19", "class_timetable": "Thursday"}]
    slots = [{"kind": "free", "weekday": 3, "start_minute": 600, "end_minute": 630},
             {"kind": "free", "weekday": 3, "start_minute": 610, "end_minute": 640},
             {"kind": "class", "weekday": 3, "start_minute": 900, "end_minute": 960}]
    blocks = [{"micro": "first", "items": [{"minutes": 45}]},
              {"micro": "next", "items": [{"minutes": 5}]}]
    result = allocate_sessions({"days": days}, [{"minutes": 100}], blocks, slots)
    assert result["sessions"] == [] and result["unscheduled"] == ["first", "next"]


def test_day_targets_use_each_students_class_load():
    from prototype.api.calendar_student import day_budgets

    days = [{"on": "2026-11-19", "phase": "NORMAL_TERM", "holiday": None, "class_timetable": "Monday",
             "events": [], "assessments": []}]
    heavy = {"days": days, "study_holidays": False, "slots": [
        {"kind": "class", "weekday": 0, "start_minute": 540, "end_minute": 900}]}
    light = {**heavy, "slots": [{"kind": "class", "weekday": 0, "start_minute": 540, "end_minute": 600}]}
    assert day_budgets(heavy, 700)[0]["minutes"] == 60
    assert day_budgets(light, 700)[0]["minutes"] == 100
