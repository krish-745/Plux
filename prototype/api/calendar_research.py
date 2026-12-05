"""Local academic dates and date-based planning context for Prototype 2."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator, model_validator
from prototype.api.calendar_rules import CALENDAR_RULES

SPRING, SUMMER, AUTUMN = "spring_2026", "summer_2026", "autumn_2026"
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
LEAD_DAYS = CALENDAR_RULES["exam_ramp_days_before"]
COHORT_ALIASES = {"first_year_2026": "first_year", "continuing_ug": "other"}
CSV_COHORTS = {"first_year": "ug_2026_intake", "other": "not_ug_2026_intake"}


def _canonical_cohort(value: str | None) -> str | None:
    return COHORT_ALIASES.get(value, value) if isinstance(value, str) else None


def _load_calendar_rows() -> tuple[dict, ...]:
    path = Path(__file__).resolve().parents[2] / "seed" / "academic_calendar.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(line for line in stream if line.strip() and not line.lstrip().startswith("#"))
        required = {"start_date", "end_date", "kind", "label", "load", "no_teaching",
                    "swap_weekday", "tentative", "applies_to"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("academic calendar CSV is missing required columns")
        rows = []
        for line, raw in enumerate(reader, 2):
            start, end = date.fromisoformat(raw["start_date"]), date.fromisoformat(raw["end_date"])
            if end < start:
                raise ValueError(f"academic calendar row {line} ends before it starts")
            if raw["applies_to"] not in {"all", *CSV_COHORTS.values()}:
                raise ValueError(f"academic calendar row {line} has an unsupported cohort")
            swap_weekday = int(raw["swap_weekday"]) if raw["swap_weekday"] else None
            if swap_weekday is not None and swap_weekday not in range(7):
                raise ValueError(f"academic calendar row {line} has an invalid timetable weekday")
            rows.append({
                "start_date": start.isoformat(), "end_date": end.isoformat(), "kind": raw["kind"],
                "label": raw["label"], "load": raw["load"] or None,
                "no_teaching": raw["no_teaching"].strip().lower() in {"true", "1", "yes"},
                "swap_weekday": swap_weekday,
                "tentative": raw["tentative"].strip().lower() in {"true", "1", "yes"},
                "applies_to": raw["applies_to"],
            })
    return tuple(sorted(rows, key=lambda row: (row["start_date"], row["end_date"], row["kind"])))


CALENDAR_ROWS = _load_calendar_rows()
_summer_registration = min(row["start_date"] for row in CALENDAR_ROWS
                           if row["kind"] == "registration" and "summer-term" in row["label"].casefold())
_autumn_anchor = min(row["start_date"] for row in CALENDAR_ROWS
                     if row["kind"] == "registration" and "orientation" in row["label"].casefold())


def _term_rows(term: str) -> tuple[dict, ...]:
    if term == SPRING:
        return tuple(row for row in CALENDAR_ROWS if row["start_date"] < _summer_registration)
    if term == SUMMER:
        return tuple(row for row in CALENDAR_ROWS if _summer_registration <= row["start_date"] < _autumn_anchor)
    return tuple(row for row in CALENDAR_ROWS if row["start_date"] >= _autumn_anchor)


def _dates(row: dict):
    current, end = date.fromisoformat(row["start_date"]), date.fromisoformat(row["end_date"])
    while current <= end:
        yield current
        current += timedelta(days=1)


def _pick(rows: tuple[dict, ...], kind: str, *, after: str | None = None,
          before: str | None = None, applies_to: str | None = None, label: str | None = None,
          occurrence: int = 0) -> dict | None:
    matches = [row for row in rows if row["kind"] == kind
               and (after is None or row["start_date"] >= after)
               and (before is None or row["start_date"] < before)
               and (applies_to is None or row["applies_to"] == applies_to)
               and (label is None or label.casefold() == row["label"].casefold())]
    return matches[occurrence] if len(matches) > occurrence else None


def _window(row: dict | None, *, as_range: bool = False):
    if row is None:
        return None
    if as_range or row["start_date"] != row["end_date"]:
        return {"start": row["start_date"], "end": row["end_date"]}
    return row["start_date"]


def _milestones(rows: tuple[dict, ...]) -> list[dict]:
    milestones = []
    for row in rows:
        if row["kind"] not in {"event", "registration", "results", "term_start", "term_end", "add_drop"}:
            continue
        item = {"event": "Campus event" if row["kind"] == "event" else "Academic milestone",
                "label": row["label"], "applies_to": row["applies_to"]}
        if row["start_date"] == row["end_date"]:
            item["date"] = row["start_date"]
        else:
            item.update(start=row["start_date"], end=row["end_date"])
        if row["load"]:
            item["load"] = row["load"]
        if row["kind"] == "registration" and row["start_date"] == "2027-01-04":
            item["event_key"] = "next_semester_registration"
        milestones.append(item)
    return milestones


def _non_teaching_days(rows: tuple[dict, ...]) -> list[dict]:
    days = []
    for row in rows:
        if not row["no_teaching"]:
            continue
        for current in _dates(row):
            days.append({"date": current.isoformat(), "reason": row["label"],
                         "applies_to": row["applies_to"]})
    return days


def _timetable_adjustments(rows: tuple[dict, ...]) -> list[dict]:
    adjustments = []
    for row in rows:
        if row["kind"] != "swap" or row["swap_weekday"] is None:
            continue
        for current in _dates(row):
            adjustments.append({"date": current.isoformat(), "follows_weekday": WEEKDAYS[row["swap_weekday"]],
                                "label": row["label"], "applies_to": row["applies_to"]})
    return adjustments


def _term_calendar(term: str, label: str, windows: dict, *, batches: dict | None = None) -> dict:
    rows = _term_rows(term)
    return {
        "label": label, "windows": {key: value for key, value in windows.items() if value is not None},
        "milestones": _milestones(rows), "non_teaching_days": _non_teaching_days(rows),
        "timetable_adjustments": _timetable_adjustments(rows), "batches": batches or {},
        "teaching_days_total": None,
    }


_spring_rows, _summer_rows, _autumn_rows = _term_rows(SPRING), _term_rows(SUMMER), _term_rows(AUTUMN)
_autumn_start = min(row["start_date"] for row in _autumn_rows if row["kind"] == "term_start")
_cohort_batches = {}
for _cohort, _applies_to in CSV_COHORTS.items():
    _start_row = _pick(_autumn_rows, "term_start", applies_to=_applies_to)
    _registration_label = "New undergraduate registration" if _cohort == "first_year" else "Registration"
    _registration_row = _pick(_autumn_rows, "registration", applies_to=_applies_to,
                              after=_autumn_anchor, before="2026-08-01", label=_registration_label)
    _induction_row = _pick(_autumn_rows, "event", applies_to=_applies_to, label="Induction")
    _add_drop_row = _pick(_autumn_rows, "add_drop", applies_to=_applies_to)
    _cohort_batches[_cohort] = {
        "registration": _registration_row["start_date"] if _registration_row else None,
        "first_day_of_instruction": _start_row["start_date"] if _start_row else None,
        "induction_program": _window(_induction_row, as_range=True),
        "add_drop_deadline": _add_drop_row["start_date"] if _add_drop_row else None,
        "timetable_adjustments": [item for item in _timetable_adjustments(_autumn_rows)
                                  if item["applies_to"] in ("all", _applies_to)],
    }


def _exam_window(rows: tuple[dict, ...], kind: str) -> dict | None:
    row = _pick(rows, kind)
    return _window(row, as_range=True)


TERMS = {
    SPRING: _term_calendar(SPRING, "Spring 2026", {
        "registration_regular": _window(_pick(_spring_rows, "registration")),
        "first_day_of_instruction": _window(_pick(_spring_rows, "term_start")),
        "add_drop_and_late_registration": _window(_pick(_spring_rows, "add_drop"), as_range=True),
        "last_day_of_instruction": _window(_pick(_spring_rows, "term_end")),
        "mid_sem_exam": _exam_window(_spring_rows, "exam_mid"),
        "mid_sem_break": _window(_pick(_spring_rows, "break"), as_range=True),
        "mid_sem_makeup_exam": _window(_pick(_spring_rows, "exam_makeup"), as_range=True),
        "end_sem_exam": _exam_window(_spring_rows, "exam_end"),
        "end_sem_makeup_exam": _window(_pick(_spring_rows, "exam_makeup", occurrence=1), as_range=True),
        "ug_vacation": _window(_pick(_spring_rows, "vacation"), as_range=True),
    }),
    SUMMER: _term_calendar(SUMMER, "Summer 2026", {
        "registration_summer": _window(_pick(_summer_rows, "registration")),
        "first_day_of_instruction": _window(_pick(_summer_rows, "term_start")),
        "mid_sem_exam": _exam_window(_summer_rows, "exam_mid"),
        "last_day_of_instruction": _window(_pick(_summer_rows, "term_end")),
        "end_sem_and_supplementary_exam": _exam_window(_summer_rows, "exam_end"),
    }),
    AUTUMN: _term_calendar(AUTUMN, "Autumn 2026", {
        "mid_sem_exam": _exam_window(_autumn_rows, "exam_mid"),
        "mid_sem_break": _window(_pick(_autumn_rows, "break"), as_range=True),
        "mid_sem_makeup_exam": _window(_pick(_autumn_rows, "exam_makeup"), as_range=True),
        "last_day_of_instruction": _window(_pick(_autumn_rows, "term_end")),
        "end_sem_exam": _exam_window(_autumn_rows, "exam_end"),
        "end_sem_makeup_exam": _window(_pick(_autumn_rows, "exam_makeup", occurrence=1), as_range=True),
        "ug_vacation": _window(_pick(_autumn_rows, "vacation"), as_range=True),
        "next_semester_registration": _window(_pick(_autumn_rows, "registration", after="2027-01-01")),
    }, batches=_cohort_batches),
}

_holidays = [{"date": row["start_date"], "name": "Holiday", "lunar_tentative": row["tentative"],
              "applies_to": row["applies_to"]}
             for row in CALENDAR_ROWS if row["kind"] == "holiday" and row["start_date"].startswith("2026-")]
CALENDAR = {
    "academic_year": "2026", "timezone": "Asia/Kolkata",
    "span": {"start_date": min(row["start_date"] for row in CALENDAR_ROWS),
             "end_date": max(row["end_date"] for row in CALENDAR_ROWS)},
    "semesters": TERMS, "holidays_2026": _holidays,
}
TIMEZONE = ZoneInfo(CALENDAR["timezone"])
START = date.fromisoformat(CALENDAR["span"]["start_date"])
END = date.fromisoformat(CALENDAR["span"]["end_date"])
AUTUMN_REGISTRATION = date.fromisoformat(
    next(row["start_date"] for row in _autumn_rows
         if row["kind"] == "registration" and row["label"] == "Registration" and
         row["applies_to"] == CSV_COHORTS["other"])
)


def _row_applies(row: dict, cohort: str | None) -> bool:
    applies_to = row.get("applies_to", "all")
    if applies_to == "all":
        return True
    canonical = _canonical_cohort(cohort)
    return canonical is not None and CSV_COHORTS.get(canonical) == applies_to


def _calendar_kinds(day: date, cohort: str | None, excluded_kinds=()) -> set[str]:
    return {row["kind"] for row in CALENDAR_ROWS
            if row["start_date"] <= day.isoformat() <= row["end_date"]
            and row["kind"] not in excluded_kinds and _row_applies(row, cohort)}


def _day_type_from_kinds(kinds: set[str], day: date) -> str:
    if "holiday" in kinds:
        return "holiday"
    if kinds & {"exam_quiz", "exam_mid", "exam_end", "exam_makeup"}:
        return "exam"
    if "break" in kinds:
        return "break"
    if "vacation" in kinds:
        return "vacation"
    if "swap" in kinds:
        return "swapped_day"
    if "event" in kinds:
        return "event"
    return "weekend" if day.weekday() >= 5 else "class_day"


def calendar_day_type(day: date, cohort: str | None = None, *, excluded_kinds=()) -> str:
    """Return the shared calendar classification from the CSV-backed facts."""
    return _day_type_from_kinds(_calendar_kinds(day, cohort, excluded_kinds), day)


class Commitment(BaseModel):
    id: str = Field(min_length=1)
    kind: Literal["exam", "makeup_exam", "project"]
    on: date
    course_id: str | None = None


class CalendarOptions(BaseModel):
    """Facts under constraints['academic_calendar']."""

    cohort: Literal["other", "first_year"] | None = None
    exam_schedule_known: bool = False
    exam_schedule_period: str | None = None
    autumn_semester_2026: int | None = Field(default=None, ge=1, le=11)
    commitments: list[Commitment] = Field(default_factory=list)

    @field_validator("cohort", mode="before")
    @classmethod
    def normalize_cohort(cls, value):
        return _canonical_cohort(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def valid_calendar_options(self):
        if self.autumn_semester_2026 is not None and self.autumn_semester_2026 % 2 == 0:
            raise ValueError("autumn_semester_2026 must be an odd semester")
        if self.cohort == "first_year" and self.autumn_semester_2026 not in (None, 1):
            raise ValueError("the entering 2026 cohort starts in semester one")
        if len({item.id for item in self.commitments}) != len(self.commitments):
            raise ValueError("calendar commitment IDs must be unique")
        return self


def local(at: datetime) -> datetime:
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("calendar timestamps must be timezone-aware")
    return at.astimezone(TIMEZONE)


def _inside(day: date, window: dict) -> bool:
    return date.fromisoformat(window["start"]) <= day <= date.fromisoformat(window["end"])


@dataclass(frozen=True)
class TermSnapshot:
    spring_semester: int | None
    autumn_semester: int | None
    spring_courses: tuple[str, ...] = ()
    summer_repeats: tuple[str, ...] = ()
    summer_exams: tuple[str, ...] = ()
    autumn_courses: tuple[str, ...] = ()
    next_spring_courses: tuple[str, ...] = ()

    def to_json(self) -> dict:
        return {key: list(value) if isinstance(value, tuple) else value for key, value in asdict(self).items()}


def semester_numbers(day: date, semester: int, options: CalendarOptions) -> tuple[int | None, int | None]:
    """Anchor the date-to-semester mapping while allowing a confirmed override for an irregular path."""
    autumn = options.autumn_semester_2026
    if options.cohort == "first_year":
        autumn = 1
    elif autumn is None and START <= day <= END:
        autumn = semester if semester % 2 else semester + (1 if day < AUTUMN_REGISTRATION else -1)
        if autumn == 1 and options.cohort == "other":
            autumn = None
    return (autumn - 1 if autumn and autumn > 1 else None), autumn


def term_snapshot(day, semester, options, draft, registered, recovery) -> TermSnapshot:
    spring, autumn = semester_numbers(day, semester, options)

    def courses(term):
        return tuple(registered.get(term, draft.get(term, ())))

    summer = recovery.get(spring, {})
    return TermSnapshot(
        spring, autumn, courses(spring), tuple(sorted(c for c, route in summer.items() if route == "repeat")),
        tuple(sorted(c for c, route in summer.items() if route == "supplementary_exam")),
        courses(autumn), courses(autumn + 1) if autumn else (),
    )


def academic_year(snapshot: TermSnapshot, options: CalendarOptions, day: date) -> dict:
    """Return the supplied year's dates alongside the student's registered or drafted term courses."""
    calendar_terms = {}
    for key, courses, semester in (
        (SPRING, snapshot.spring_courses, snapshot.spring_semester),
        (SUMMER, snapshot.summer_repeats + snapshot.summer_exams, snapshot.spring_semester),
        (AUTUMN, snapshot.autumn_courses, snapshot.autumn_semester),
    ):
        source = TERMS[key]
        windows = {name: value for name, value in source["windows"].items() if name != "faculty_vacation"}
        choices = {}
        if key == AUTUMN:
            choices = source["batches"]
            track = choices.get(options.cohort)
            if track:
                windows.update({k: track[k] for k in (
                "registration", "first_day_of_instruction", "induction_program", "add_drop_deadline",
                    "late_registration_with_fine",
                ) if k in track and track[k] is not None})
        adjustments = source.get("timetable_adjustments", ())
        if choices and options.cohort in choices:
            adjustments = choices[options.cohort]["timetable_adjustments"]
        calendar_terms[key] = {
            "label": source["label"], "semester": semester, "course_ids": list(courses),
            "windows": windows, "milestones": source["milestones"], "timetable_adjustments": list(adjustments),
            "non_teaching_days": source["non_teaching_days"], "teaching_days_reported": source["teaching_days_total"],
        }
        if choices and options.cohort is None:
            calendar_terms[key]["cohort_options"] = choices
    calendar_terms[SUMMER]["repeat_courses"] = list(snapshot.summer_repeats)
    calendar_terms[SUMMER]["supplementary_courses"] = list(snapshot.summer_exams)
    return {
        "year": CALENDAR["academic_year"], "timezone": TIMEZONE.key, "span": CALENDAR["span"],
        "date_status": "covered" if START <= day <= END else "outside_coverage", "cohort": options.cohort,
        "terms": calendar_terms, "holidays": CALENDAR["holidays_2026"],
        "commitments": [item.model_dump(mode="json") for item in options.commitments],
    }


@dataclass(frozen=True)
class Day:
    on: date
    phase: str
    term: str | None
    courses: tuple[str, ...]
    vacation: bool
    tracks_uncertain: bool
    class_timetable: str | None
    holiday: dict | None
    timetable_adjustment: dict | None
    non_teaching_reason: str | None
    events: tuple[dict, ...]
    exam_prep: tuple[dict, ...]
    assessments: tuple[dict, ...]
    freeze_streak: bool
    calendar_type: str

    def to_json(self) -> dict:
        return {
            **asdict(self), "on": self.on.isoformat(), "courses": list(self.courses),
            "events": list(self.events), "exam_prep": list(self.exam_prep), "assessments": list(self.assessments),
        }


def _institutional_exams(snapshot: TermSnapshot) -> list[dict]:
    windows = []
    for term, enabled in (
        (SPRING, snapshot.spring_semester is not None),
        (SUMMER, bool(snapshot.summer_repeats or snapshot.summer_exams)),
        (AUTUMN, snapshot.autumn_semester is not None),
    ):
        if not enabled:
            continue
        for key, win in TERMS[term]["windows"].items():
            if key == "mid_sem_exam" and term == SUMMER and not snapshot.summer_repeats:
                continue
            if key not in (
                "mid_sem_exam", "mid_sem_makeup_exam", "end_sem_exam", "end_sem_makeup_exam",
                "end_sem_and_supplementary_exam",
            ):
                continue
            windows.append({"id": f"{term}:{key}", "kind": "exam_window", "term": term, **win})
    return windows


def resolve_week(
    monday: date, snapshot: TermSnapshot, options: CalendarOptions, *,
    work_exams: tuple[Commitment, ...] = (), fallback_courses: tuple[str, ...] = (),
    overrides: tuple[dict, ...] = (),
) -> list[Day]:
    explicit = {item.id: item for item in (*options.commitments, *work_exams)}
    # Two surfaces can describe the same course exam. Keep the more specific calendar entry when available.
    real = list({(item.kind, item.on, item.course_id or item.id): item for item in explicit.values()}.values())
    # Only replace broad institutional windows when the student confirms that
    # their own exam schedule is complete. An empty complete list means no exams.
    institutional_exams = _institutional_exams(snapshot)
    exams = [exam for exam in institutional_exams if not (
        options.exam_schedule_known and (options.exam_schedule_period is None or (
            exam["start"].startswith(options.exam_schedule_period[:4]) and
            ((options.exam_schedule_period.endswith("spring") and exam["term"] == SPRING) or
             (options.exam_schedule_period.endswith("autumn") and exam["term"] == AUTUMN))
        ))
    )]
    holidays = {h["date"]: h for h in CALENDAR["holidays_2026"] if _row_applies(h, options.cohort)}
    days = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        cancelled = any(str(row["day"]) == day.isoformat() and row["kind"] == "cancel_holiday"
                        and _override_applies(row, options.cohort) for row in overrides)
        applicable_holidays = {k: v for k, v in holidays.items() if not cancelled or k != day.isoformat()}
        days.append(_resolve_day(day, snapshot, options, real, exams, applicable_holidays, fallback_courses,
                                 institutional_exams=institutional_exams,
                                 cancelled_holiday=cancelled and day.isoformat() in holidays))
    return [_apply_overrides(day, options, overrides) for day in days]


def _apply_overrides(day: Day, options: CalendarOptions, overrides: tuple[dict, ...]) -> Day:
    """Overlay admin changes on the seed; a closure wins over a timetable adjustment."""
    entries = [row for row in overrides if str(row["day"]) == day.on.isoformat()
               and _override_applies(row, options.cohort)]
    if not entries:
        return day
    excluded_kinds = {kind.removeprefix("cancel_") for kind in (row["kind"] for row in entries)
                      if kind.startswith("cancel_")}
    calendar_kinds = _calendar_kinds(day.on, options.cohort, excluded_kinds)
    calendar_kinds.update(row["kind"] for row in entries if row["kind"] in {"holiday", "swap", "event"})
    calendar_type = _day_type_from_kinds(calendar_kinds, day.on)
    events = tuple(event for event in day.events if not (
        event.get("event") == "Campus event" and any(row["kind"] == "cancel_event" for row in entries)
    )) + tuple({"event": row["label"], "kind": row["kind"], "source": "admin", "load": row.get("load", "medium")}
                                for row in entries)
    closure = next((row for row in entries if row["kind"] == "holiday"), None)
    swap = next((row for row in reversed(entries) if row["kind"] == "swap"), None)
    if closure:
        return replace(day, holiday={"date": day.on.isoformat(), "name": closure["label"],
                                     "lunar_tentative": False}, class_timetable=None,
                       freeze_streak=True, events=events, calendar_type="holiday")
    if any(row["kind"] == "cancel_swap" for row in entries) and day.timetable_adjustment:
        weekday_count = 6 if day.term == SUMMER else 5
        normal = WEEKDAYS[day.on.weekday()] if day.on.weekday() < weekday_count else None
        if day.phase not in ("NORMAL_TERM", "SUMMER_TERM", "PRE_EXAM_WEEK") or day.holiday or day.non_teaching_reason:
            normal = None
        day = replace(day, class_timetable=normal, timetable_adjustment=None)
    confirmed_holiday = day.holiday and not day.holiday.get("lunar_tentative")
    if swap and day.phase in ("NORMAL_TERM", "SUMMER_TERM", "PRE_EXAM_WEEK") and not confirmed_holiday and not day.non_teaching_reason:
        return replace(day, class_timetable=swap["follows_weekday"], timetable_adjustment=swap, events=events,
                       calendar_type=calendar_type)
    return replace(day, events=events, calendar_type=calendar_type)


def _resolve_day(day, snapshot, options, real, exams, holidays, fallback_courses, *, institutional_exams=(),
                 cancelled_holiday=False) -> Day:
    iso = day.isoformat()
    source_term, courses, phase, vacation = None, fallback_courses, "UNKNOWN", False
    class_start = None
    track = TERMS[AUTUMN]["batches"].get(options.cohort)
    common_autumn_start = max(cohort["first_day_of_instruction"] for cohort in TERMS[AUTUMN]["batches"].values())
    spring_vacation = TERMS[SPRING]["windows"]["ug_vacation"]
    summer = TERMS[SUMMER]["windows"]
    summer_exam_window = summer["end_sem_and_supplementary_exam"]
    summer_exam_prep = date.fromisoformat(summer_exam_window["start"]) - timedelta(days=LEAD_DAYS)
    tracks_uncertain = False
    if START <= day <= END:
        if iso < spring_vacation["start"]:
            source_term, courses = SPRING, snapshot.spring_courses
            class_start = TERMS[SPRING]["windows"]["first_day_of_instruction"]
            phase = "NORMAL_TERM" if snapshot.spring_semester else "BETWEEN_TERMS"
            if iso < class_start:
                courses, phase = (), "BETWEEN_TERMS"
        elif day < AUTUMN_REGISTRATION:
            summer_teaching = bool(snapshot.summer_repeats) and (
                summer["registration_summer"] <= iso <= summer_exam_window["end"]
            )
            summer_exam = bool(snapshot.summer_exams) and (
                summer_exam_prep <= day <= date.fromisoformat(summer_exam_window["end"])
            )
            vacation = _inside(day, spring_vacation)
            if summer_teaching or summer_exam:
                source_term, phase = SUMMER, "SUMMER_TERM" if summer_teaching else "SUMMER_EXAM_PREP"
                courses = snapshot.summer_repeats + (snapshot.summer_exams if summer_exam else ())
                if summer_teaching:
                    class_start = TERMS[SUMMER]["windows"]["first_day_of_instruction"]
            else:
                source_term = SPRING if vacation else SUMMER
                courses, phase = (), "VACATION_BREAK" if vacation else "BETWEEN_TERMS"
        else:
            source_term = AUTUMN
            vacation = _inside(day, TERMS[AUTUMN]["windows"]["ug_vacation"])
            if iso <= TERMS[AUTUMN]["windows"]["end_sem_exam"]["end"]:
                tracks_uncertain = track is None
                if snapshot.autumn_semester:
                    class_start = track["first_day_of_instruction"] if track else common_autumn_start
                    phase = "NORMAL_TERM" if iso >= class_start else "BETWEEN_TERMS" if track else "COHORT_UNKNOWN"
                    courses = snapshot.autumn_courses if iso >= class_start else ()
                else:
                    courses, phase = (), "BETWEEN_TERMS"
            else:
                courses, phase = (), "VACATION_BREAK" if vacation else "BETWEEN_TERMS"

    source = TERMS.get(source_term, {})
    windows = source.get("windows", {})
    events = []
    for term, term_data in TERMS.items():
        events.extend(
            {"term": term, **{**event, "event": event.get("event_key", event["event"])}}
            for event in term_data["milestones"]
            if _row_applies(event, options.cohort) and (
                event.get("date") == iso or ("start" in event and _inside(day, event))
            )
        )
    if source_term == AUTUMN and track:
        events.extend({"term": AUTUMN, "event": key} for key in (
            "registration", "late_registration_with_fine", "add_drop_deadline",
        ) if track.get(key) == iso)
        if track.get("induction_program") and _inside(day, track["induction_program"]):
            events.append({"term": AUTUMN, "event": "induction"})

    holiday = holidays.get(iso) if START <= day <= END else None
    no_classes = next((e["reason"] for e in source.get("non_teaching_days", ())
                       if e["date"] == iso and _row_applies(e, options.cohort)), None)
    if cancelled_holiday or (holiday and holiday["lunar_tentative"]):
        no_classes = None  # the source explicitly says this holiday date may change
    swaps = (
        track["timetable_adjustments"] if source_term == AUTUMN and track else source.get("timetable_adjustments", ())
    )
    swap = next((s for s in swaps if s["date"] == iso and _row_applies(s, options.cohort)), None)
    if phase == "NORMAL_TERM" and "mid_sem_break" in windows and _inside(day, windows["mid_sem_break"]):
        phase = "MIDSEM_BREAK"
    # Generic exam windows estimate urgency. Only dated, applicable exams are reported as confirmed.
    exam_period = [e for e in exams if _inside(day, e)]
    generic = [e for e in exam_period if iso not in e.get("exclude_dates", ())]
    assessments = [item.model_dump(mode="json") for item in real if item.on == day]
    prep = [
        item.model_dump(mode="json") for item in real
        if item.kind != "project" and 1 <= (item.on - day).days <= LEAD_DAYS
    ]
    prep.extend(e for e in exams if 1 <= (date.fromisoformat(e["start"]) - day).days <= LEAD_DAYS)
    events.extend({"event": "record_assessment_result", "commitment_id": item.id}
                  for item in real if item.on == day - timedelta(days=1))
    instruction = (
        class_start and iso >= class_start and iso <= windows["last_day_of_instruction"]
        and phase in ("NORMAL_TERM", "SUMMER_TERM") and not (holiday and not holiday["lunar_tentative"])
        and not no_classes and not any(_inside(day, window) for window in institutional_exams)
    )
    timetable = None
    if instruction and (swap or day.weekday() < (6 if source_term == SUMMER else 5)):
        timetable = swap["follows_weekday"] if swap else WEEKDAYS[day.weekday()]
    if exam_period or any(item["kind"] != "project" for item in assessments):
        phase = "EXAM_WINDOW"
    elif assessments:
        phase = "PROJECT_ASSESSMENT"
    elif prep:
        phase = "PRE_EXAM_WEEK"
    if not courses and (assessments or prep):
        courses = tuple(dict.fromkeys(e["course_id"] for e in (*assessments, *prep) if e.get("course_id")))
    if generic or any(item["kind"] != "project" for item in assessments):
        timetable = None
    freeze_streak = any(item["kind"] != "project" for item in assessments) or bool(
        holiday and not holiday["lunar_tentative"]
    )
    return Day(
        day, phase, source_term, courses, vacation, tracks_uncertain, timetable, holiday, swap, no_classes,
        tuple(events), tuple(prep), tuple(assessments + generic), freeze_streak,
        calendar_day_type(day, options.cohort, excluded_kinds=("holiday",) if cancelled_holiday else ()),
    )


def _override_applies(row: dict, cohort: str | None) -> bool:
    override_cohort = _canonical_cohort(row.get("cohort"))
    return row.get("cohort") == "all" or (cohort is not None and override_cohort == cohort)
