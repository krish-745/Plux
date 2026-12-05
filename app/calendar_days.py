"""Academic-calendar lookup and admin hooks for calendar rows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Mapping

from sqlalchemy import Engine, select, or_
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import AcademicCalendar


# Calendar weights are product lead to confirm.
WEIGHT_NORMAL = 1.0
WEIGHT_EXAM = 1.5
WEIGHT_FEST = 1.5
WEIGHT_HOLIDAY = 0.25
WEIGHT_BREAK = 0.7
WEIGHT_VACATION = 0.7
WEIGHT_EVENT_LIGHT = 0.85
WEIGHT_EVENT_MEDIUM = 1.0
WEIGHT_EVENT_HEAVY = 1.2

_EVENT_WEIGHTS = {
    "light": WEIGHT_EVENT_LIGHT,
    "medium": WEIGHT_EVENT_MEDIUM,
    "heavy": WEIGHT_EVENT_HEAVY,
}
_EXAM_KINDS = {"exam_quiz", "exam_mid", "exam_end", "exam_makeup"}
_VALID_KINDS = {
    "term_start", "term_end", "add_drop", "registration", "exam_quiz", "exam_mid",
    "exam_end", "exam_makeup", "holiday", "break", "swap", "event", "vacation", "results",
}
_ROW_FIELDS = (
    "start_date", "end_date", "kind", "label", "load", "no_teaching", "swap_weekday",
    "tentative", "applies_to",
)


@dataclass(frozen=True)
class DayInfo:
    day_type: str
    weight: float
    load: str | None
    no_teaching: bool
    class_weekday: int
    labels: list[str]
    stress: bool


def _as_date(value: date | str) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def _cohort_tag(cohort: str) -> str:
    return {"first_year": "ug_2026_intake", "other": "not_ug_2026_intake"}.get(cohort, cohort)


def _rows_for_day(day: date, cohort: str, engine: Engine | None) -> list[AcademicCalendar]:
    target = engine or get_engine()
    query = select(AcademicCalendar).where(
        AcademicCalendar.start_date <= day.isoformat(),
        AcademicCalendar.end_date >= day.isoformat(),
        or_(AcademicCalendar.applies_to == "all", AcademicCalendar.applies_to == _cohort_tag(cohort)),
    ).order_by(AcademicCalendar.id)
    with Session(target) as session:
        return list(session.scalars(query))


def day_info(day: date | str, cohort: str = "all", *, engine: Engine | None = None) -> DayInfo:
    """Return the current calendar facts for a date; each call reads the database anew."""
    target_day = _as_date(day)
    rows = _rows_for_day(target_day, cohort, engine)
    kinds = {row.kind for row in rows}
    exam = bool(kinds & _EXAM_KINDS)
    fest = any(row.kind == "event" and "fest" in row.label.casefold() for row in rows)
    swaps = [row for row in rows if row.kind == "swap" and row.swap_weekday is not None]
    events = [row for row in rows if row.kind == "event"]

    if "holiday" in kinds:
        day_type = "holiday"
    elif exam:
        day_type = "exam"
    elif "break" in kinds:
        day_type = "break"
    elif "vacation" in kinds:
        day_type = "vacation"
    elif swaps:
        day_type = "swapped_day"
    elif events:
        day_type = "event"
    elif target_day.weekday() >= 5:
        day_type = "weekend"
    else:
        day_type = "class_day"

    if exam:
        weight = WEIGHT_EXAM
    elif fest:
        weight = WEIGHT_FEST
    elif "holiday" in kinds:
        weight = WEIGHT_HOLIDAY
    elif "break" in kinds:
        weight = WEIGHT_BREAK
    elif "vacation" in kinds:
        weight = WEIGHT_VACATION
    elif events:
        weight = max((_EVENT_WEIGHTS.get(row.load or "", WEIGHT_NORMAL) for row in events), default=WEIGHT_NORMAL)
    else:
        weight = WEIGHT_NORMAL

    load_order = {"light": 0, "medium": 1, "heavy": 2}
    load = max((row.load for row in events if row.load), key=lambda value: load_order[value], default=None)
    return DayInfo(
        day_type=day_type,
        weight=weight,
        load=load,
        no_teaching=any(
            (row.kind in {"holiday", "break", "vacation"} or row.no_teaching)
            and not (row.kind == "holiday" and row.tentative)
            for row in rows
        ),
        class_weekday=swaps[0].swap_weekday if swaps else target_day.weekday(),
        labels=[row.label for row in rows],
        stress=bool(kinds & {"exam_mid", "exam_end", "exam_makeup"}) or fest,
    )


def days_to_next_exam_block(
    day: date | str, cohort: str = "all", *, engine: Engine | None = None
) -> int | None:
    """Return zero in an exam block, otherwise days until the next block begins."""
    target_day = _as_date(day)
    target = engine or get_engine()
    query = select(AcademicCalendar).where(
        AcademicCalendar.kind.in_(_EXAM_KINDS),
        AcademicCalendar.end_date >= target_day.isoformat(),
        or_(AcademicCalendar.applies_to == "all", AcademicCalendar.applies_to == _cohort_tag(cohort)),
    ).order_by(AcademicCalendar.start_date, AcademicCalendar.id)
    with Session(target) as session:
        rows = list(session.scalars(query))
    if any(row.start_date <= target_day.isoformat() <= row.end_date for row in rows):
        return 0
    next_row = next((row for row in rows if row.start_date > target_day.isoformat()), None)
    return (date.fromisoformat(next_row.start_date) - target_day).days if next_row else None


def _clean_row(values: Mapping[str, Any]) -> dict[str, Any]:
    row = {key: values.get(key) for key in _ROW_FIELDS}
    required = ("start_date", "end_date", "kind", "label", "applies_to")
    if any(row[key] in (None, "") for key in required):
        raise ValueError("start_date, end_date, kind, label, and applies_to are required")
    start, end = date.fromisoformat(str(row["start_date"])), date.fromisoformat(str(row["end_date"]))
    if end < start:
        raise ValueError("end_date must be on or after start_date")
    row["start_date"], row["end_date"] = start.isoformat(), end.isoformat()
    row["kind"] = str(row["kind"])
    if row["kind"] not in _VALID_KINDS:
        raise ValueError(f"unsupported calendar kind: {row['kind']}")
    row["label"] = str(row["label"])
    if row["applies_to"] not in ("all", "ug_2026_intake", "not_ug_2026_intake"):
        raise ValueError("applies_to must be all, ug_2026_intake, or not_ug_2026_intake")
    if row["load"] in (None, ""):
        row["load"] = None
    elif row["load"] not in _EVENT_WEIGHTS:
        raise ValueError("load must be light, medium, heavy, or blank")
    if row["swap_weekday"] in (None, ""):
        row["swap_weekday"] = None
    else:
        value = row["swap_weekday"]
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            raise ValueError("swap_weekday must be an integer from 0 (Monday) to 6 (Sunday)")
        try:
            row["swap_weekday"] = int(value)
        except ValueError:
            raise ValueError("swap_weekday must be an integer from 0 (Monday) to 6 (Sunday)") from None
        if not 0 <= row["swap_weekday"] <= 6:
            raise ValueError("swap_weekday must be from 0 (Monday) to 6 (Sunday)")
    if row["kind"] == "swap" and row["swap_weekday"] is None:
        raise ValueError("swap rows require swap_weekday")
    for key in ("no_teaching", "tentative"):
        value = row[key]
        row[key] = value if isinstance(value, bool) else str(value).strip().lower() in {"true", "1", "yes"}
    return row


def add_calendar_row(values: Mapping[str, Any], *, engine: Engine | None = None) -> int:
    """Admin hook: add one row and return its id. The next lookup sees it immediately."""
    row = AcademicCalendar(**_clean_row(values))
    with Session(engine or get_engine()) as session:
        session.add(row)
        session.commit()
        return row.id


def update_calendar_row(row_id: int, changes: Mapping[str, Any], *, engine: Engine | None = None) -> bool:
    """Admin hook: change or move one row; returns False when the id is absent."""
    with Session(engine or get_engine()) as session:
        row = session.get(AcademicCalendar, row_id)
        if row is None:
            return False
        values = {field: getattr(row, field) for field in _ROW_FIELDS}
        values.update({key: value for key, value in changes.items() if key in _ROW_FIELDS})
        for key, value in _clean_row(values).items():
            setattr(row, key, value)
        session.commit()
        return True


def delete_calendar_row(row_id: int, *, engine: Engine | None = None) -> bool:
    """Admin hook: delete one row; returns False when the id is absent."""
    with Session(engine or get_engine()) as session:
        row = session.get(AcademicCalendar, row_id)
        if row is None:
            return False
        session.delete(row)
        session.commit()
        return True
