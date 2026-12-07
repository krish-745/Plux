"""Term results and their projection into the planner's student profile."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from experiments.prototype_1_3.ordinance import PASS_GRADE_POINT
from experiments.prototype_1_3.schemas import StudentProfile

ACADEMIC_RECORD_SCHEMA = """
CREATE TABLE IF NOT EXISTS academic_record (
    student_id TEXT NOT NULL REFERENCES students (student_id) ON DELETE CASCADE,
    term INTEGER NOT NULL CHECK (term > 0),
    course_code TEXT NOT NULL CHECK (trim(course_code) <> ''),
    revision INTEGER NOT NULL CHECK (revision > 0),
    credits DOUBLE PRECISION NOT NULL CHECK (credits >= 0),
    grade_scale DOUBLE PRECISION NOT NULL CHECK (grade_scale > 0),
    grade DOUBLE PRECISION NOT NULL CHECK (grade BETWEEN 0 AND grade_scale),
    result TEXT NOT NULL CHECK (result IN ('passed', 'failed')),
    backlog BOOLEAN NOT NULL,
    repeat BOOLEAN NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('student', 'transcript', 'admin')),
    PRIMARY KEY (student_id, term, course_code, revision)
);
"""

# Adminer edits the current view. The trigger queues the proposed change against
# the revision the viewer saw. The API validates and replans before publishing it.
ACADEMIC_RECORD_VIEW_SCHEMA = """
CREATE TABLE IF NOT EXISTS academic_record_pending (
    id BIGSERIAL PRIMARY KEY,
    student_id TEXT NOT NULL,
    term INTEGER NOT NULL,
    course_code TEXT NOT NULL,
    expected_revision INTEGER NOT NULL,
    changes JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS academic_record_pending_student ON academic_record_pending (student_id, id);
CREATE OR REPLACE VIEW academic_record_current AS
    SELECT DISTINCT ON (student_id, term, course_code) *
    FROM academic_record ORDER BY student_id, term, course_code, revision DESC;
CREATE OR REPLACE FUNCTION queue_academic_record_edit() RETURNS trigger AS $f$
BEGIN
    IF (NEW.student_id, NEW.term, NEW.course_code, NEW.revision, NEW.source)
        IS DISTINCT FROM (OLD.student_id, OLD.term, OLD.course_code, OLD.revision, OLD.source) THEN
        RAISE EXCEPTION 'Edit credits, grade scale, grade, result, backlog or repeat on this view';
    END IF;
    IF NEW IS DISTINCT FROM OLD THEN
        EXECUTE format(
            'INSERT INTO %I.academic_record_pending (student_id, term, course_code, expected_revision, changes)
             VALUES ($1, $2, $3, $4, $5)', TG_TABLE_SCHEMA)
        USING OLD.student_id, OLD.term, OLD.course_code, OLD.revision,
            to_jsonb(NEW) - ARRAY['student_id', 'term', 'course_code', 'revision', 'source'];
    END IF;
    RETURN NEW;
END $f$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS academic_record_edit ON academic_record_current;
CREATE TRIGGER academic_record_edit INSTEAD OF UPDATE ON academic_record_current
    FOR EACH ROW EXECUTE FUNCTION queue_academic_record_edit();
"""


class AcademicRecordEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    term: int = Field(gt=0)
    course_code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    credits: float = Field(ge=0)
    grade_scale: float = Field(gt=0)
    grade: float = Field(ge=0)
    result: Literal["passed", "failed"]
    backlog: bool = False
    repeat: bool = False
    source: Literal["student", "transcript", "admin"]

    @model_validator(mode="after")
    def grade_within_scale(self) -> Self:
        if self.grade > self.grade_scale:
            raise ValueError("grade exceeds grade scale")
        return self


class AcademicRecordRow(AcademicRecordEntry):
    student_id: str
    revision: int = Field(gt=0)


class AcademicRecordConflict(ValueError):
    """A record's expected revision no longer matches its current revision."""


def transcript_entries(
    completed_courses: dict[str, float], courses: list[dict], aliases: dict[str, str]
) -> list[AcademicRecordEntry]:
    """Seed documented passing marks using the seed transcript's original terms and credits."""
    entries = {}
    for course in courses:
        code = aliases.get(course["code"], course["code"])
        grade = course.get("grade_point")
        if (code not in completed_courses or grade is None or grade < PASS_GRADE_POINT
                or course.get("semester") is None or course.get("credits") is None):
            continue
        entries[course["semester"], code] = AcademicRecordEntry(
            term=course["semester"], course_code=code, credits=course["credits"],
            grade_scale=10, grade=grade, result="passed",
            repeat=course.get("repeat", False), source="transcript",
        )
    return list(entries.values())


def project_academic_record(profile: StudentProfile, latest: list[AcademicRecordRow]) -> StudentProfile:
    """Use the latest passing grade and award credits once, in the first passing term."""
    if not latest:
        return profile
    completed = dict(profile.completed_courses)
    credits_by_term: dict[int, float] = {}
    earned: set[str] = set()
    for row in latest:
        completed.pop(row.course_code, None)
    for row in sorted(latest, key=lambda r: (r.term, r.course_code)):
        credits_by_term.setdefault(row.term, 0.0)
        if row.result == "passed":
            completed[row.course_code] = row.grade / row.grade_scale
            if row.course_code not in earned:
                earned.add(row.course_code)
                credits_by_term[row.term] += row.credits
    return profile.model_copy(update={"completed_courses": completed, "credits_done_by_term": credits_by_term})


def record_cpi(latest: list[AcademicRecordRow]) -> float | None:
    """CPI on the 10-point scale from the latest row of every term and course: each course counts once at its best
    grade (R066, the better of an old and a repeat grade), weighted by credits. A course with no pass counts as F, 0
    (R064). None when no row carries credits."""
    best: dict[str, tuple[float, float]] = {}
    for row in latest:
        points = row.grade * 10 / row.grade_scale if row.result == "passed" else 0.0
        if row.credits > 0 and (row.course_code not in best or points > best[row.course_code][0]):
            best[row.course_code] = (points, row.credits)
    credits = sum(c for _, c in best.values())
    return round(sum(p * c for p, c in best.values()) / credits, 2) if credits else None
