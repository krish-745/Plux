"""Fix 13: FUNDA_DEMO_DATE sets the real date the calendar anchors on; unset or bad means today."""

from __future__ import annotations

from datetime import date, datetime

from prototype.api import calendar_research as calendar
from prototype.api import calendar_student


def test_demo_date_sets_the_anchor_date(monkeypatch):
    monkeypatch.setenv("FUNDA_DEMO_DATE", "2026-10-19")
    assert calendar_student.today_date() == date(2026, 10, 19)


def test_unset_or_bad_demo_date_means_today(monkeypatch):
    today = datetime.now(calendar.TIMEZONE).date()
    monkeypatch.delenv("FUNDA_DEMO_DATE", raising=False)
    assert calendar_student.today_date() == today
    monkeypatch.setenv("FUNDA_DEMO_DATE", "19 Oct")
    assert calendar_student.today_date() == today


def _compose_default() -> date:
    import re
    from pathlib import Path

    compose = (Path(__file__).resolve().parents[2] / "compose.yaml").read_text()
    found = re.search(r"FUNDA_DEMO_DATE: \$\{FUNDA_DEMO_DATE-(\d{4}-\d{2}-\d{2})\}", compose)
    assert found, "compose.yaml must default FUNDA_DEMO_DATE"
    return date.fromisoformat(found.group(1))


def test_compose_ships_a_teaching_day_default():
    """The default demo date is a normal-term teaching day: no holiday, a class timetable, not a vacation or exam week
    (19 and 20 Oct 2026 are holidays, so Today had nothing to start)."""
    d = _compose_default()
    assert d == date(2026, 10, 21)
    day = calendar.resolve_week(d, calendar.TermSnapshot(4, 5, autumn_courses=("course",)),
                                calendar.CalendarOptions(cohort="continuing_ug"))[0]
    assert day.phase == "NORMAL_TERM" and day.holiday is None and not day.vacation
    assert day.class_timetable is not None
