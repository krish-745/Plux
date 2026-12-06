"""Local academic dates and date-based planning context for Prototype 2."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, model_validator

CALENDAR = json.loads(Path(__file__).with_name("academic_calendar_2026.json").read_text(encoding="utf-8"))
TIMEZONE = ZoneInfo(CALENDAR["timezone"])
SPRING, SUMMER, AUTUMN = "spring_2026", "summer_2026", "autumn_2026"
TERMS = CALENDAR["semesters"]
START = date.fromisoformat(CALENDAR["span"]["start_date"])
END = date.fromisoformat(CALENDAR["span"]["end_date"])
AUTUMN_REGISTRATION = date.fromisoformat(TERMS[AUTUMN]["batches"]["continuing_ug"]["registration"])
LEAD_DAYS = 10
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class Commitment(BaseModel):
    id: str = Field(min_length=1)
    kind: Literal["exam", "makeup_exam", "project"]
    on: date
    course_id: str | None = None


class CalendarOptions(BaseModel):
    """Facts under constraints['academic_calendar']."""

    cohort: Literal["continuing_ug", "first_year_2026"] | None = None
    autumn_semester_2026: int | None = Field(default=None, ge=1)
    commitments: list[Commitment] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_calendar_options(self):
        if self.autumn_semester_2026 is not None and self.autumn_semester_2026 % 2 == 0:
            raise ValueError("autumn_semester_2026 must be an odd semester")
        if self.cohort == "first_year_2026" and self.autumn_semester_2026 not in (None, 1):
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

    @classmethod
    def from_json(cls, data: dict) -> TermSnapshot:
        return cls(
            spring_semester=data["spring_semester"], autumn_semester=data["autumn_semester"],
            spring_courses=tuple(data["spring_courses"]), summer_repeats=tuple(data["summer_repeats"]),
            summer_exams=tuple(data["summer_exams"]), autumn_courses=tuple(data["autumn_courses"]),
            next_spring_courses=tuple(data["next_spring_courses"]),
        )


def semester_numbers(day: date, semester: int, options: CalendarOptions) -> tuple[int | None, int | None]:
    """Anchor the date-to-semester mapping while allowing a confirmed override for an irregular path."""
    autumn = options.autumn_semester_2026
    if options.cohort == "first_year_2026":
        autumn = 1
    elif autumn is None and START <= day <= END:
        autumn = semester if semester % 2 else semester + (1 if day < AUTUMN_REGISTRATION else -1)
        if autumn == 1 and options.cohort == "continuing_ug":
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
                ) if k in track})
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
            if key not in ("mid_sem_exam", "end_sem_exam", "end_sem_and_supplementary_exam"):
                continue
            windows.append({"id": f"{term}:{key}", "kind": "exam_window", "term": term, **win})
    return windows


def resolve_week(
    monday: date, snapshot: TermSnapshot, options: CalendarOptions, *,
    work_exams: tuple[Commitment, ...] = (), fallback_courses: tuple[str, ...] = (),
) -> list[Day]:
    explicit = {item.id: item for item in (*options.commitments, *work_exams)}
    # Two surfaces can describe the same course exam. Keep the more specific calendar entry when available.
    real = list({(item.kind, item.on, item.course_id or item.id): item for item in explicit.values()}.values())
    exams = _institutional_exams(snapshot)
    holidays = {h["date"]: h for h in CALENDAR["holidays_2026"]}
    return [
        _resolve_day(monday + timedelta(days=offset), snapshot, options, real, exams, holidays, fallback_courses)
        for offset in range(7)
    ]


def _resolve_day(day, snapshot, options, real, exams, holidays, fallback_courses) -> Day:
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
        # Keep registration, results and milestones visible when they cross a term boundary.
        for name, entry in term_data["windows"].items():
            if name.startswith(("registration", "add_drop", "next_semester", "supplementary_registration")) and (
                (isinstance(entry, str) and entry == iso) or (isinstance(entry, dict) and _inside(day, entry))
            ):
                events.append({"term": term, "event": name})
        events.extend({"term": term, **event} for event in term_data["milestones"]
                      if event.get("date") == iso or ("start" in event and _inside(day, event)))
    if source_term == AUTUMN and track:
        events.extend({"term": AUTUMN, "event": key} for key in (
            "registration", "late_registration_with_fine", "add_drop_deadline",
        ) if track.get(key) == iso)
        if "induction_program" in track and _inside(day, track["induction_program"]):
            events.append({"term": AUTUMN, "event": "induction"})

    holiday = holidays.get(iso) if START <= day <= END else None
    no_classes = next((e["reason"] for e in source.get("non_teaching_days", ()) if e["date"] == iso), None)
    swaps = (
        track["timetable_adjustments"] if source_term == AUTUMN and track else source.get("timetable_adjustments", ())
    )
    swap = next((s for s in swaps if s["date"] == iso), None)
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
        and phase in ("NORMAL_TERM", "SUMMER_TERM") and not holiday and not no_classes and not generic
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
    )
