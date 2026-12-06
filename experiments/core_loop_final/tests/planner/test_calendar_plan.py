from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.planner import calendar_plan as cal
from experiments.core_loop_final.planner.split_allocator import StudyTime, advising_policy, day_shares, evidence_signal
from experiments.core_loop_final.planner.weekly import WeekOptions, _fit_work, _workload, week_start

SNAPSHOT = cal.TermSnapshot(4, 5, ("spring",), ("repeat",), ("supplementary",), ("autumn",), ("next",))
CONTINUING = cal.CalendarOptions(cohort="continuing_ug")


def days(start, snapshot=SNAPSHOT, options=CONTINUING):
    return {day.on.isoformat(): day for day in cal.resolve_week(date.fromisoformat(start), snapshot, options)}


def test_local_week_and_ten_day_revision():
    at = datetime(2026, 2, 8, 19, tzinfo=UTC)
    assert week_start(at) == date(2026, 2, 9)
    week = days("2026-02-09")
    assert week["2026-02-10"].phase == "NORMAL_TERM"
    assert week["2026-02-11"].phase == "PRE_EXAM_WEEK"
    assert not week["2026-02-11"].freeze_streak


def test_mixed_weeks_exam_holidays_and_confirmed_commitments():
    week = days("2026-09-28")
    assert week["2026-09-28"].phase == "EXAM_WINDOW"
    assert week["2026-09-29"].phase == "MIDSEM_BREAK"
    assert week["2026-10-02"].holiday["name"] == "Mahatma Gandhi's Birthday"
    assert week["2026-10-02"].class_timetable is None
    assert not week["2026-10-04"].assessments

    may = days("2026-04-27")
    assert may["2026-05-01"].phase == "EXAM_WINDOW" and not may["2026-05-01"].assessments
    assert days("2026-11-23")["2026-11-24"].assessments == ()

    options = cal.CalendarOptions(commitments=[
        cal.Commitment(id="my-exam", kind="exam", on=date(2026, 12, 11), course_id="autumn"),
    ])
    week = days("2026-12-07", options=options)
    assert week["2026-12-07"].phase == "PRE_EXAM_WEEK"
    assert week["2026-12-11"].vacation and week["2026-12-11"].freeze_streak
    assert week["2026-12-11"].assessments[0]["id"] == "my-exam"
    assert week["2026-12-12"].phase == "VACATION_BREAK"
    assert any(e["event"] == "record_assessment_result" for e in week["2026-12-12"].events)


def test_cohort_timetable_and_calendar_coverage():
    beginner = cal.CalendarOptions(cohort="first_year_2026")
    assert days("2026-07-27")["2026-07-28"].class_timetable == "Tuesday"
    assert days("2026-07-27", options=beginner)["2026-07-28"].class_timetable is None
    assert days("2026-07-27", options=cal.CalendarOptions())["2026-07-28"].phase == "COHORT_UNKNOWN"
    assert days("2026-08-03", options=beginner)["2026-08-04"].class_timetable == "Tuesday"
    assert days("2026-11-16")["2026-11-20"].class_timetable == "Monday"
    assert days("2026-11-16")["2026-11-21"].phase == "EXAM_WINDOW"
    assert days("2027-01-04")["2027-01-05"].phase == "UNKNOWN"
    assert cal.semester_numbers(date(2026, 5, 23), 4, CONTINUING) == (4, 5)
    assert cal.semester_numbers(date(2026, 12, 28), 6, CONTINUING) == (4, 5)


def test_full_calendar_resolves_every_date_after_snapshot_round_trip():
    restored = cal.TermSnapshot.from_json(SNAPSHOT.to_json())
    assert restored == SNAPSHOT
    monday = cal.START - timedelta(days=cal.START.weekday())
    resolved = [
        day
        for offset in range(0, (cal.END - monday).days + 1, 7)
        for day in cal.resolve_week(monday + timedelta(days=offset), restored, CONTINUING)
        if cal.START <= day.on <= cal.END
    ]
    assert [day.on for day in resolved] == [
        cal.START + timedelta(days=offset) for offset in range((cal.END - cal.START).days + 1)
    ]
    assert all(day.class_timetable is None for day in resolved if day.holiday)
    assert {day.term for day in resolved if day.class_timetable} == {cal.SPRING, cal.SUMMER, cal.AUTUMN}


def test_summer_repeats_and_supplementary_only():
    clean = cal.TermSnapshot(4, 5)
    only_supplementary = cal.TermSnapshot(4, 5, summer_exams=("supplementary",))
    assert days("2026-06-01", clean)["2026-06-01"].phase == "VACATION_BREAK"
    assert days("2026-06-01", only_supplementary)["2026-06-01"].phase == "VACATION_BREAK"
    assert days("2026-06-01")["2026-06-03"].class_timetable == "Saturday"
    assert days("2026-06-08")["2026-06-14"].phase == "EXAM_WINDOW"
    july = days("2026-07-13", only_supplementary)
    assert july["2026-07-13"].phase == "PRE_EXAM_WEEK"
    assert july["2026-07-13"].class_timetable is None
    assert july["2026-07-15"].courses == ("supplementary",)


def test_dated_deadline_never_uses_minutes_after_it():
    options = WeekOptions(items=[
        {"id": "exam", "kind": "exam", "minutes": 55, "due_on": "2026-11-20"},
        {"id": "past", "kind": "mandatory", "minutes": 20, "due_on": "2026-11-14"},
    ])
    monday, friday, saturday = date(2026, 11, 16), date(2026, 11, 20), date(2026, 11, 21)
    days_in_week = cal.resolve_week(monday, SNAPSHOT, CONTINUING)
    time_left = StudyTime(120, days_in_week, {friday: 25, saturday: 95})
    required, _, _, overdue = _workload(options, monday, monday + timedelta(days=6))
    blocks, _ = _fit_work(required, time_left, 20)
    assert sum(block["minutes"] for block in blocks) == 25
    assert {block["study_date"] for block in blocks} == {friday.isoformat()}
    assert overdue[0]["id"] == "past"


def test_next_week_exam_releases_early_preparation_on_the_first_eligible_day():
    options = WeekOptions(items=[
        {"id": "exam", "kind": "exam", "minutes": 40, "due_on": "2026-12-11"},
    ])
    monday = date(2026, 11, 30)
    week = cal.resolve_week(monday, SNAPSHOT, CONTINUING)
    time_left = StudyTime(100, week, {monday: 70, monday + timedelta(days=1): 30})
    required, upcoming, _, _ = _workload(options, monday, monday + timedelta(days=6))
    blocks, _ = _fit_work(upcoming, time_left, 25)
    assert not required
    assert sum(block["minutes"] for block in blocks) == 30
    assert {block["study_date"] for block in blocks} == {"2026-12-01"}


def test_observed_weakness_and_exam_change_share_without_fake_cpi():
    week = cal.resolve_week(date(2026, 2, 9), SNAPSHOT, CONTINUING)
    day = date(2026, 2, 9)
    view = SimpleNamespace(
        skill_id="test", n_answers=2, mastery=0.4, state=SimpleNamespace(updated_at=datetime(2026, 2, 8, tzinfo=UTC)),
    )
    signal = evidence_signal([view], {"test": date(2026, 1, 6)}, day, total_mapped=4)
    assert signal["observed_skills"] == 1 and signal["mapped_skills"] == 4
    weak, detail = day_shares(week, cpi=None, spi=None, floor=7, mode="STANDARD_BALANCED",
                              evidence=signal, preset="GOAL_SPRINT", sprint_windows=[])
    view.mastery = 0.9
    strong, _ = day_shares(
        week, cpi=None, spi=None, floor=7, mode="STANDARD_BALANCED",
        evidence=evidence_signal([view], {}, day, total_mapped=4), preset="BALANCED", sprint_windows=[],
    )
    assert detail["cpi"] is None and detail["goal_sprint_lock"] == "exam_or_revision"
    assert day in weak and weak[day] > strong[day]
    assert weak[day + timedelta(days=2)] > weak[day]


@pytest.mark.parametrize(("cpi", "floor", "semester", "backlogs", "expected"), [
    (4.5, 7, 1, 0, "RECOVERY"), (6, 7, 4, 0, "PROTECTED_GROWTH"),
    (8.4, 7, 5, 0, "ACCELERATOR"), (None, 7, 1, 0, "STANDARD_BALANCED"),
])
def test_advising_policy(cpi, floor, semester, backlogs, expected):
    assert advising_policy(cpi, floor, semester, backlogs, 0)["mode"] == expected
