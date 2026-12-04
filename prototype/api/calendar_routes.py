"""Read-only calendar preview, using the Prototype 2 calendar resolver."""

from datetime import date, datetime, timedelta
from math import floor
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from prototype.api import calendar_research as calendar

router = APIRouter(prefix="/api/calendar", tags=["academic calendar"])
admin_router = APIRouter(prefix="/api/admin/calendar", tags=["admin calendar"])


class WeekRequest(BaseModel):
    on: date
    options: calendar.CalendarOptions = Field(default_factory=calendar.CalendarOptions)
    spring_semester: int | None = Field(default=None, ge=1, le=12)
    autumn_semester: int | None = Field(default=None, ge=1, le=12)
    spring_courses: list[str] = Field(default_factory=list)
    autumn_courses: list[str] = Field(default_factory=list)
    summer_repeats: list[str] = Field(default_factory=list)
    summer_exams: list[str] = Field(default_factory=list)


class CalendarOverride(BaseModel):
    day: date
    cohort: Literal["all", "other", "first_year", "continuing_ug", "first_year_2026"] = "all"
    kind: Literal["holiday", "swap", "event", "cancel_holiday", "cancel_swap", "cancel_event"]
    label: Literal["Holiday", "Class schedule change", "Campus event", "Calendar correction"]
    follows_weekday: Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"] | None = None
    load: Literal["light", "medium", "heavy"] = "medium"

    @field_validator("cohort", mode="before")
    @classmethod
    def normalize_cohort(cls, value):
        if value is None or value == "all":
            return value
        return calendar._canonical_cohort(value) if isinstance(value, str) else value


class StudentCalendarSettings(BaseModel):
    cohort: Literal["other", "first_year", "continuing_ug", "first_year_2026"] | None = None
    study_holidays: bool = False
    exam_schedule_known: bool = False

    @field_validator("cohort", mode="before")
    @classmethod
    def normalize_cohort(cls, value):
        return calendar._canonical_cohort(value) if isinstance(value, str) else value


class StudentExam(BaseModel):
    exam_date: date
    course_id: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")


class StudentTimeSlot(BaseModel):
    kind: Literal["class", "free"]
    weekday: int = Field(ge=0, le=6)
    start_minute: int = Field(ge=0, le=1439)
    end_minute: int = Field(ge=1, le=1440)
    course_id: str | None = Field(default=None, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")

    @model_validator(mode="after")
    def ordered(self):
        if self.end_minute <= self.start_minute:
            raise ValueError("End time must be after start time")
        if self.kind == "free" and self.course_id:
            raise ValueError("Free time does not have a course")
        return self


def _overrides(start: date, end: date) -> tuple[dict, ...]:
    from prototype.api import db
    with db.cursor() as cur:
        cur.execute("SELECT day, cohort, kind, label, follows_weekday, load FROM p1_calendar_overrides "
                    "WHERE day BETWEEN %s AND %s ORDER BY cohort, kind", (start, end))
        return tuple(dict(row) for row in cur.fetchall())


@router.post("/week")
def calendar_week(request: WeekRequest) -> dict:
    """Return a preview for explicit inputs; do not infer a student's courses or cohort."""
    monday = request.on - timedelta(days=request.on.weekday())
    snapshot = calendar.TermSnapshot(
        request.spring_semester, request.autumn_semester,
        tuple(request.spring_courses), tuple(request.summer_repeats),
        tuple(request.summer_exams), tuple(request.autumn_courses),
    )
    return {
        "week_start": monday.isoformat(),
        "days": [day.to_json() for day in calendar.resolve_week(
            monday, snapshot, request.options, overrides=_overrides(monday, monday + timedelta(days=6)))],
    }


@admin_router.get("/overrides")
def list_overrides(start: date, end: date) -> list[dict]:
    if end < start:
        raise HTTPException(400, "End date must not precede start date")
    return list(_overrides(start, end))


@admin_router.put("/overrides")
def put_override(entry: CalendarOverride) -> dict:
    from prototype.api import db
    labels = {"holiday": "Holiday", "swap": "Class schedule change", "event": "Campus event",
              "cancel_holiday": "Calendar correction", "cancel_swap": "Calendar correction",
              "cancel_event": "Calendar correction"}
    if entry.label != labels[entry.kind] or (entry.kind == "swap") != (entry.follows_weekday is not None):
        raise HTTPException(422, "Choose the matching generic label and weekday for the event type")
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_overrides (day, cohort, kind, label, follows_weekday, load) "
                    "VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (day, cohort, kind) DO UPDATE "
                    "SET label=EXCLUDED.label, follows_weekday=EXCLUDED.follows_weekday, load=EXCLUDED.load",
                    (entry.day, entry.cohort, entry.kind, entry.label, entry.follows_weekday, entry.load))
    return {"saved": True, **entry.model_dump(mode="json")}


@admin_router.delete("/overrides")
def delete_override(day: date, cohort: Literal["all", "other", "first_year", "continuing_ug", "first_year_2026"],
                    kind: Literal["holiday", "swap", "event", "cancel_holiday", "cancel_swap", "cancel_event"]) -> dict:
    from prototype.api import db
    cohort = "all" if cohort == "all" else calendar._canonical_cohort(cohort)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_calendar_overrides WHERE day=%s AND cohort=%s AND kind=%s", (day, cohort, kind))
        return {"deleted": cur.rowcount == 1}


@router.get("/student/{sid}")
def student_calendar(sid: str) -> dict:
    from prototype.api import calendar_student
    from prototype.api.engine import world
    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, "Student not found")
    return calendar_student.week(w, sid)


@router.put("/student/{sid}/settings")
def set_student_calendar(sid: str, settings: StudentCalendarSettings) -> dict:
    from prototype.api import calendar_student, db
    from prototype.api.engine import world
    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, "Student not found")
    clock = w.clock(sid)
    default_cohort = calendar_student._profile_cohort(w.profile(sid), datetime.now(calendar.TIMEZONE).date())
    config = calendar_student.settings(sid, clock, default_cohort)
    period = calendar_student.exam_period(config["anchor_date"] + timedelta(days=floor(clock)))
    with db.cursor() as cur:
        cur.execute("UPDATE p1_calendar_settings SET cohort=%s, study_holidays=%s, exam_schedule_known=%s, "
                    "exam_schedule_period=%s WHERE student_id=%s",
                    (settings.cohort or config["cohort"], settings.study_holidays, settings.exam_schedule_known,
                     period if settings.exam_schedule_known else None, sid))
    return calendar_student.week(w, sid)


@router.post("/student/{sid}/exams")
def add_student_exam(sid: str, exam: StudentExam) -> dict:
    from prototype.api import db
    from prototype.api.engine import world
    if sid not in world().student_ids:
        raise HTTPException(404, "Student not found")
    exam_id = uuid4().hex
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_exams (student_id, id, exam_date, course_id) VALUES (%s,%s,%s,%s)",
                    (sid, exam_id, exam.exam_date, exam.course_id.upper()))
        cur.execute("UPDATE p1_calendar_settings SET exam_schedule_known=false, exam_schedule_period=NULL WHERE student_id=%s", (sid,))
    return {"id": exam_id, "exam_date": exam.exam_date.isoformat(), "course_id": exam.course_id.upper()}


@router.delete("/student/{sid}/exams/{exam_id}")
def delete_student_exam(sid: str, exam_id: str) -> dict:
    from prototype.api import db
    from prototype.api.engine import world
    if sid not in world().student_ids:
        raise HTTPException(404, "Student not found")
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_calendar_exams WHERE student_id=%s AND id=%s", (sid, exam_id))
        deleted = cur.rowcount == 1
        if deleted:
            cur.execute("UPDATE p1_calendar_settings SET exam_schedule_known=false, exam_schedule_period=NULL WHERE student_id=%s", (sid,))
        return {"deleted": deleted}


@router.post("/student/{sid}/slots")
def add_student_slot(sid: str, slot: StudentTimeSlot) -> dict:
    from prototype.api import db
    from prototype.api.engine import world
    if sid not in world().student_ids:
        raise HTTPException(404, "Student not found")
    slot_id = uuid4().hex
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_calendar_slots (student_id, id, kind, weekday, start_minute, end_minute, course_id) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (sid, slot_id, slot.kind, slot.weekday, slot.start_minute, slot.end_minute,
                     slot.course_id.upper() if slot.course_id else None))
    return {"id": slot_id, **slot.model_dump()}


@router.delete("/student/{sid}/slots/{slot_id}")
def delete_student_slot(sid: str, slot_id: str) -> dict:
    from prototype.api import db
    from prototype.api.engine import world
    if sid not in world().student_ids:
        raise HTTPException(404, "Student not found")
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_calendar_slots WHERE student_id=%s AND id=%s", (sid, slot_id))
        return {"deleted": cur.rowcount == 1}
