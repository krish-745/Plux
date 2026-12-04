"""Calendar persistence checks; run against a disposable PostgreSQL database."""
from datetime import date
import os

import pytest

from prototype.api import calendar_research as calendar
from prototype.api import calendar_routes, db


@pytest.fixture
def calendar_tables():
    if os.environ.get("T207_DISPOSABLE_DB") != "1":
        pytest.skip("set T207_DISPOSABLE_DB=1 only for a disposable test database")
    with db.cursor() as cur:
        cur.execute(db.P1_SCHEMA)
        cur.execute("TRUNCATE p1_calendar_overrides, p1_calendar_settings, p1_calendar_exams, p1_calendar_slots")
    yield
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_calendar_overrides, p1_calendar_settings, p1_calendar_exams, p1_calendar_slots")


def test_database_edit_is_read_on_next_request_and_reset_restores_seed(calendar_tables):
    request = calendar_routes.WeekRequest(on=date(2026, 11, 19), autumn_semester=5,
        options=calendar.CalendarOptions(cohort="continuing_ug"))
    before = calendar_routes.calendar_week(request)["days"][3]
    assert before["class_timetable"] == "Monday"
    calendar_routes.put_override(calendar_routes.CalendarOverride(
        day=date(2026, 11, 19), kind="holiday", label="Holiday"))
    changed = calendar_routes.calendar_week(request)["days"][3]
    assert changed["class_timetable"] is None and changed["holiday"]["name"] == "Holiday"
    db.truncate(("p1_calendar_overrides", "p1_calendar_settings", "p1_calendar_exams", "p1_calendar_slots"))
    restored = calendar_routes.calendar_week(request)["days"][3]
    assert restored["class_timetable"] == "Monday" and restored["holiday"] is None


def test_holiday_freeze_does_not_consume_rest_day():
    from prototype.api.progress import _runs

    runs = _runs({0, 2, 4}, 4, {1, 3})
    assert [runs[d] for d in range(5)] == [1, 1, 2, 2, 3]
    assert _runs({0, 2, 4}, 4)[4] != 3


def test_student_clock_uses_persisted_anchor_and_admin_holiday(calendar_tables):
    from types import SimpleNamespace
    from prototype.api import calendar_student

    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_settings (student_id, anchor_date, cohort) VALUES (%s, %s, %s)",
                    ("test-student", date(2026, 11, 16), "continuing_ug"))
    calendar_routes.put_override(calendar_routes.CalendarOverride(
        day=date(2026, 11, 19), kind="holiday", label="Holiday"))
    world = SimpleNamespace(clock=lambda sid: 3.0,
                            profile=lambda sid: SimpleNamespace(current_semester=5, registered_courses=[]))
    info = calendar_student.week(world, "test-student")
    assert info["today"] == "2026-11-19" and info["days"][3]["holiday"]["name"] == "Holiday"
    assert any(r["kind"] == "exam" and r["days_until"] == 2 for r in info["reminders"])
    assert 3 in calendar_student.frozen_days(world, "test-student", 0, 4)


def test_today_hides_study_step_only_when_holiday_is_off(monkeypatch):
    from types import SimpleNamespace
    from prototype.api import views

    week = {"calendar": {"today": "2026-11-19", "study_holidays": False,
                         "days": [{"on": "2026-11-19", "holiday": {"name": "Holiday"}}]},
            "blocks": [{"assessed": 1, "minutes": 10, "items": [{"id": "q", "activity": "quiz_item"}]}],
            "reviews_due": [], "minutes": 10, "outside": [], "exam_week": False}
    monkeypatch.setattr(views, "week", lambda w, sid: week)
    monkeypatch.setattr(views, "answered_this_week", lambda w, sid: set())
    monkeypatch.setattr(views, "is_done", lambda item, done: False)
    monkeypatch.setattr(views, "history", lambda w, sid: [])
    monkeypatch.setattr(views, "student_card", lambda w, sid: {})
    monkeypatch.setattr(views, "readiness", lambda w, sid: {})
    monkeypatch.setattr(views.pts, "compute", lambda w, sid: {})
    monkeypatch.setattr(views, "coverage", lambda *args: {})
    w = SimpleNamespace(clock=lambda sid: 3.0, store=SimpleNamespace(latest_plan=lambda sid: {"version": 1}))
    assert views.today(w, "s")["step"] is None
    week["calendar"]["study_holidays"] = True
    assert views.today(w, "s")["step"] is week["blocks"][0]


def test_complete_personal_schedules_produce_different_exam_days(calendar_tables):
    from types import SimpleNamespace
    from prototype.api import calendar_student

    with db.cursor() as cur:
        for sid in ("one", "two", "none"):
            cur.execute("INSERT INTO p1_calendar_settings (student_id, anchor_date, cohort, exam_schedule_known, exam_schedule_period) "
                        "VALUES (%s,%s,%s,true,%s)", (sid, date(2026, 11, 16), "continuing_ug", "2026-autumn"))
        cur.execute("INSERT INTO p1_calendar_exams VALUES (%s,%s,%s,%s)",
                    ("one", "exam1", date(2026, 11, 19), "C1"))
        cur.execute("INSERT INTO p1_calendar_exams VALUES (%s,%s,%s,%s)",
                    ("two", "exam2", date(2026, 11, 20), "C2"))
    w = SimpleNamespace(clock=lambda sid: 3.0,
                        profile=lambda sid: SimpleNamespace(current_semester=5, registered_courses=["C1"]))
    first = calendar_student.week(w, "one")
    second = calendar_student.week(w, "two")
    no_exam = calendar_student.week(w, "none")
    assert first["days"][3]["assessments"][0]["course_id"] == "C1"
    assert first["days"][3]["freeze_streak"]
    assert not second["days"][3]["assessments"]
    assert second["days"][4]["assessments"][0]["course_id"] == "C2"
    assert not any(day["assessments"] for day in no_exam["days"])
    first_targets = calendar_student.day_budgets(first, 700)
    second_targets = calendar_student.day_budgets(second, 700)
    assert first_targets[2]["minutes"] < second_targets[2]["minutes"]
    assert 3 in calendar_student.frozen_days(w, "one", 0, 6)
    assert 3 not in calendar_student.frozen_days(w, "two", 0, 6)
    calendar_student.copy_calendar(w, "one", "one~sim")
    copied = calendar_student.week(w, "one~sim")
    assert copied["today"] == first["today"] and copied["exams"] == first["exams"]
    assert copied["exam_schedule_known"]
    next_term = SimpleNamespace(clock=lambda sid: 50.0,
                                profile=lambda sid: SimpleNamespace(current_semester=6, registered_courses=[]))
    assert not calendar_student.week(next_term, "one")["exam_schedule_known"]


def test_daily_simulation_skips_student_holiday(calendar_tables):
    from random import Random
    from threading import RLock
    from types import SimpleNamespace
    from prototype.api.simulator import study_day

    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_settings (student_id, anchor_date, cohort) VALUES (%s,%s,%s)",
                    ("sim", date(2026, 11, 19), "continuing_ug"))
    calendar_routes.put_override(calendar_routes.CalendarOverride(
        day=date(2026, 11, 19), kind="holiday", label="Holiday"))
    state = {"clock": 0.0}
    w = SimpleNamespace(lock=RLock(), clock=lambda sid: state["clock"],
                        set_clock=lambda sid, value: state.update(clock=value),
                        profile=lambda sid: SimpleNamespace(weekly_hours_available=7, current_semester=5,
                                                            registered_courses=[]))
    sim = SimpleNamespace(sid="sim", persona=SimpleNamespace(budget=1), start=0,
                          forget=lambda day: None, studies_today=lambda day, rng: True)
    result = study_day(w, sim, 0, Random(1))
    assert not result["studied"] and state["clock"] == 1
