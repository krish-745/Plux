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


def test_compose_ships_a_teaching_week_default():
    from pathlib import Path

    compose = (Path(__file__).resolve().parents[2] / "compose.yaml").read_text()
    assert "FUNDA_DEMO_DATE: ${FUNDA_DEMO_DATE-2026-10-19}" in compose
