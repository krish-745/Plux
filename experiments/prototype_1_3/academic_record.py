"""Term results and their projection into the planner's student profile."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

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
