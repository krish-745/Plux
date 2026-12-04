from __future__ import annotations

import csv
from datetime import date, timedelta

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.calendar_days import (
    WEIGHT_EXAM,
    WEIGHT_HOLIDAY,
    add_calendar_row,
    day_info,
    days_to_next_exam_block,
    delete_calendar_row,
    update_calendar_row,
)
from app.config import ROOT
from app.models import AcademicCalendar
from app.seed import init, migrate, reset


def test_every_date_between_first_term_start_and_last_term_end_has_type_and_weight(engine) -> None:
    with Session(engine) as session:
        first_start = session.scalar(
            select(AcademicCalendar.start_date)
            .where(AcademicCalendar.kind == "term_start")
            .order_by(AcademicCalendar.start_date)
            .limit(1)
        )
        last_end = session.scalar(
            select(AcademicCalendar.end_date)
            .where(AcademicCalendar.kind == "term_end")
            .order_by(AcademicCalendar.end_date.desc())
            .limit(1)
        )
    assert first_start is not None and last_end is not None
    current = date.fromisoformat(first_start)
    end = date.fromisoformat(last_end)
    while current <= end:
        info = day_info(current, engine=engine)
        assert info.day_type in {"class_day", "holiday", "exam", "break", "event", "swapped_day", "weekend", "vacation"}
        assert isinstance(info.day_type, str) and info.day_type
        assert info.weight is not None and info.weight > 0
        assert 0 <= info.class_weekday <= 6
        current += timedelta(days=1)


def test_holiday_priority_and_overlapping_facts_are_preserved(engine) -> None:
    assert day_info("2026-01-26", engine=engine).day_type == "holiday"
    holiday = day_info("2026-11-08", engine=engine)
    assert holiday.day_type == "holiday"
    assert "Holiday" in holiday.labels
    assert "Campus event" in holiday.labels
    assert holiday.no_teaching
    assert holiday.weight == WEIGHT_HOLIDAY


def test_last_class_day_precedes_exam_window(engine) -> None:
    last_class = day_info("2026-11-20", engine=engine)
    exam_start = day_info("2026-11-21", engine=engine)
    assert "Last day of classes" in last_class.labels
    assert "End-semester exams" not in last_class.labels
    assert "Last day of classes" not in exam_start.labels
    assert "End-semester exams" in exam_start.labels


def test_tentative_holiday_keeps_classes_but_confirmed_holiday_and_fest_do_not(engine) -> None:
    tentative = day_info("2026-08-26", engine=engine)
    assert tentative.day_type == "holiday" and not tentative.no_teaching
    assert day_info("2026-01-26", engine=engine).no_teaching
    assert day_info("2026-02-06", engine=engine).no_teaching


def test_upgrade_corrects_old_seed_without_replacing_admin_edits(engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("UPDATE academic_calendar SET start_date='2026-11-21', end_date='2026-11-21' "
                          "WHERE kind='term_end' AND start_date='2026-11-20'"))
        conn.execute(text("UPDATE academic_calendar SET label='Admin holiday' WHERE kind='holiday' "
                          "AND start_date='2026-01-26'"))
        conn.execute(text("UPDATE alembic_version SET version_num='0002'"))
    migrate(engine)
    assert "Last day of classes" in day_info("2026-11-20", engine=engine).labels
    assert "Last day of classes" not in day_info("2026-11-21", engine=engine).labels
    assert "Admin holiday" in day_info("2026-01-26", engine=engine).labels


def test_swapped_saturday_and_cohort_filter(engine) -> None:
    spring_swap = day_info("2026-01-17", engine=engine)
    assert spring_swap.day_type == "swapped_day"
    assert spring_swap.class_weekday == 0
    intake = day_info("2026-08-29", cohort="ug_2026_intake", engine=engine)
    assert day_info("2026-08-29", cohort="first_year", engine=engine) == intake
    assert day_info("2026-08-29", cohort="other", engine=engine) == day_info(
        "2026-08-29", cohort="not_ug_2026_intake", engine=engine)
    other = day_info("2026-08-29", cohort="all", engine=engine)
    assert intake.class_weekday == 1
    assert other.class_weekday == 5


def test_every_cohort_scoped_csv_row_only_applies_to_its_cohort(engine) -> None:
    with (ROOT / "seed" / "academic_calendar.csv").open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(line for line in stream if not line.startswith("#"))
        scoped = [row for row in rows if row["applies_to"] != "all"]
    assert scoped
    for row in scoped:
        first_year = day_info(row["start_date"], cohort="ug_2026_intake", engine=engine)
        other = day_info(row["start_date"], cohort="not_ug_2026_intake", engine=engine)
        intended, excluded = ((first_year, other) if row["applies_to"] == "ug_2026_intake" else (other, first_year))
        assert row["label"] in intended.labels, row
        assert row["label"] not in excluded.labels, row


def test_prototype_and_app_resolvers_agree_for_every_seed_date_and_cohort(engine) -> None:
    from prototype.api.calendar_research import CALENDAR_ROWS, CalendarOptions, TermSnapshot, resolve_week

    start = min(date.fromisoformat(row["start_date"]) for row in CALENDAR_ROWS)
    end = max(date.fromisoformat(row["end_date"]) for row in CALENDAR_ROWS)
    cohorts = (("first_year", "ug_2026_intake"), ("other", "not_ug_2026_intake"))
    for prototype_cohort, app_cohort in cohorts:
        cache = {}
        current = start
        while current <= end:
            monday = current - timedelta(days=current.weekday())
            if monday not in cache:
                resolved = resolve_week(monday, TermSnapshot(None, None), CalendarOptions(cohort=prototype_cohort))
                cache[monday] = {day.on: day for day in resolved}
            expected = day_info(current, cohort=app_cohort, engine=engine).day_type
            assert cache[monday][current].calendar_type == expected, (current, prototype_cohort)
            current += timedelta(days=1)


def test_exam_weight_and_ramp_distance(engine) -> None:
    assert day_info("2026-02-21", engine=engine).weight == WEIGHT_EXAM
    assert days_to_next_exam_block("2026-02-10", engine=engine) == 11
    assert days_to_next_exam_block("2026-02-22", engine=engine) == 0


def test_days_to_next_exam_block_is_one_day_before_every_block(engine) -> None:
    with Session(engine) as session:
        starts = session.scalars(
            select(AcademicCalendar.start_date)
            .where(AcademicCalendar.kind.in_(("exam_quiz", "exam_mid", "exam_end", "exam_makeup")))
            .distinct()
            .order_by(AcademicCalendar.start_date)
        ).all()
    assert starts
    for start in starts:
        day_before = date.fromisoformat(start) - timedelta(days=1)
        assert days_to_next_exam_block(day_before, engine=engine) == 1


def test_admin_add_move_delete_is_visible_on_next_lookup(engine) -> None:
    values = {
        "start_date": "2026-01-07", "end_date": "2026-01-07", "kind": "holiday",
        "label": "Holiday", "load": None, "no_teaching": True, "swap_weekday": None,
        "tentative": False, "applies_to": "all",
    }
    row_id = add_calendar_row(values, engine=engine)
    assert day_info("2026-01-07", engine=engine).day_type == "holiday"
    assert update_calendar_row(row_id, {"start_date": "2026-01-08", "end_date": "2026-01-08"}, engine=engine)
    assert day_info("2026-01-07", engine=engine).day_type == "class_day"
    assert day_info("2026-01-08", engine=engine).day_type == "holiday"
    assert delete_calendar_row(row_id, engine=engine)
    assert day_info("2026-01-08", engine=engine).day_type == "class_day"


def test_startup_seeds_missing_calendar_and_reset_restores_seed(engine) -> None:
    with engine.begin() as conn:
        conn.execute(delete(AcademicCalendar))
    seeded = init(engine, ROOT / "seed")
    assert seeded["academic_calendar"] > 0
    with Session(engine) as session:
        first_term_start = session.scalar(
            select(AcademicCalendar).where(AcademicCalendar.kind == "term_start")
            .order_by(AcademicCalendar.start_date).limit(1)
        )
    assert first_term_start is not None
    first_term_start_id = first_term_start.id
    first_term_start_date = first_term_start.start_date
    assert delete_calendar_row(first_term_start_id, engine=engine)
    assert "Classes begin" not in day_info(first_term_start_date, engine=engine).labels
    row_id = add_calendar_row({
        "start_date": "2026-01-07", "end_date": "2026-01-07", "kind": "holiday",
        "label": "Surprise holiday", "applies_to": "all", "no_teaching": True,
    }, engine=engine)
    assert day_info("2026-01-07", engine=engine).day_type == "holiday"
    reset(engine, ROOT / "seed")
    assert day_info("2026-01-07", engine=engine).day_type == "class_day"
    assert "Classes begin" in day_info(first_term_start_date, engine=engine).labels
    assert not delete_calendar_row(row_id, engine=engine)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"start_date": "2026-01-08", "end_date": "2026-01-07"}, "end_date must be on or after start_date"),
        ({"kind": "unknown"}, "unsupported calendar kind"),
        ({"load": "extreme"}, "load must be light, medium, heavy, or blank"),
        ({"kind": "swap", "swap_weekday": 7}, "swap_weekday must be from 0 (Monday) to 6 (Sunday)"),
        ({"kind": "swap", "swap_weekday": "Monday"}, "swap_weekday must be an integer from 0 (Monday) to 6 (Sunday)"),
    ],
)
def test_admin_add_rejects_invalid_calendar_values(engine, changes, message) -> None:
    values = {
        "start_date": "2026-01-07", "end_date": "2026-01-07", "kind": "holiday",
        "label": "Holiday", "applies_to": "all", "no_teaching": True,
    }
    values.update(changes)
    with pytest.raises(ValueError) as error:
        add_calendar_row(values, engine=engine)
    assert message in str(error.value)


def test_admin_update_rejects_invalid_calendar_values(engine) -> None:
    row_id = add_calendar_row({
        "start_date": "2026-01-07", "end_date": "2026-01-07", "kind": "holiday",
        "label": "Holiday", "applies_to": "all", "no_teaching": True,
    }, engine=engine)
    with pytest.raises(ValueError, match="end_date must be on or after start_date"):
        update_calendar_row(row_id, {"end_date": "2026-01-06"}, engine=engine)
    assert "Holiday" in day_info("2026-01-07", engine=engine).labels
