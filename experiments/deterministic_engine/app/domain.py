"""Plain types shared by the planner, the validator and the API. No solver code here."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from app.llm.schemas import FORMATS, RuleSpec


class Weights(BaseModel):
    model_config = ConfigDict(extra="forbid")
    coverage: int = Field(default=10, ge=0, le=100)  # per goal-skill weight point covered
    format: int = Field(default=2, ge=0, le=100)  # per course in a preferred format
    risk: int = Field(default=1, ge=0, le=100)  # per difficulty point, scaled by CGPA risk
    time: int = Field(default=1, ge=0, le=100)  # per term of delay
    filler: int = Field(default=5, ge=0, le=100)  # per course that serves no goal, core or rule


class KeepItem(BaseModel):
    model_config = ConfigDict(frozen=True)
    term: int
    course_code: str


class SkillMilestone(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["project", "internship", "exam"]
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    goal_id: str
    skill_id: str
    within_terms: int = Field(ge=1)


class BlockedMilestone(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["exam_window", "booking"]
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def check_dates(self) -> BlockedMilestone:
        if self.end_date < self.start_date:
            raise ValueError("end_date precedes start_date")
        return self


MilestoneInput = Annotated[SkillMilestone | BlockedMilestone, Field(discriminator="kind")]
MilestoneReason = Literal["no_eligible_offering", "insufficient_days", "conflicts_with_exam_window",
                          "conflicts_with_booking", "conflicts_with_calendar", "constraint_conflict"]


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: str
    goal_ids: list[str] = Field(min_length=1, max_length=3)
    horizon_terms: int = Field(default=4, ge=1, le=8)
    start_term: int | None = None
    rules: list[RuleSpec] = Field(default_factory=list)  # student-set rules for this request
    preferred_formats: list[str] | None = None  # None: use the student's stored preference
    focus_skill_ids: list[str] = Field(default_factory=list)
    weights: Weights = Field(default_factory=Weights)
    keep: list[KeepItem] = Field(default_factory=list)  # pinned items (re-planning)
    # Courses taken in frozen past terms with no grade recorded yet: counted as passed, teach nothing.
    assume_passed: list[str] = Field(default_factory=list)
    milestones: list[MilestoneInput] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def serialize(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if not self.milestones:
            data.pop("milestones", None)
        return data

    def model_post_init(self, _ctx: Any) -> None:
        if len({m.id for m in self.milestones}) != len(self.milestones):
            raise ValueError("milestone IDs must be unique")
        if any(isinstance(m, SkillMilestone) and m.goal_id not in self.goal_ids for m in self.milestones):
            raise ValueError("skill milestones must belong to a requested goal")
        if self.preferred_formats is not None:
            bad = [f for f in self.preferred_formats if f not in FORMATS]
            if bad:
                raise ValueError(f"unknown formats {bad}")


class PlanItem(BaseModel):
    term: int
    course_code: str
    title: str
    credits: int
    weekly_hours: int
    format: str
    timeslot: str | None
    covers: list[str]  # goal skills this course teaches that the student hasn't mastered
    serves_goals: list[str]
    reason: str  # goal | core | prerequisite | required | filler | kept | milestone; history: taken | failed
    frozen: bool = False
    study_day: date | None = None

    @model_serializer(mode="wrap")
    def serialize(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if self.study_day is None:
            data.pop("study_day", None)
        return data


class TermSummary(BaseModel):
    term: int
    name: str
    credits: int
    weekly_hours: int
    courses: list[str]


class GoalCoverage(BaseModel):
    goal_id: str
    required: list[str]
    already_mastered: list[str]
    covered_by_plan: list[str]
    not_covered: dict[str, str]  # skill -> why


class MilestoneStatus(BaseModel):
    milestone_id: str
    goal_id: str
    name: str
    skill_id: str
    deadline_term: int
    status: str  # already_mastered | met | unreachable
    met_by: str | None = None  # course code
    note: str = ""
    kind: Literal["skill", "project", "internship", "exam"] | None = None
    reason_code: MilestoneReason | None = None

    @model_serializer(mode="wrap")
    def serialize(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        for field in ("kind", "reason_code"):
            if getattr(self, field) is None:
                data.pop(field, None)
        return data


class PlanContent(BaseModel):
    student_id: str
    goal_ids: list[str]
    start_term: int
    end_term: int
    items: list[PlanItem]
    terms: list[TermSummary]
    coverage: list[GoalCoverage]
    milestones: list[MilestoneStatus]
    objective: int
    solver_status: str
    blocked_windows: list[BlockedMilestone] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def serialize(self, handler: SerializerFunctionWrapHandler):
        data = handler(self)
        if not self.blocked_windows:
            data.pop("blocked_windows", None)
        return data

    def canonical(self) -> str:
        return canonical_json(self.model_dump(mode="json"))

    def digest(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()


class ConflictItem(BaseModel):
    group: str  # e.g. rule:R-MAXCR, prereq:CS304<-CS204, core:CS203
    kind: str  # rule | prereq | core | milestone | hours_cap | keep | calendar
    detail: str
    relaxable: bool
    data: dict[str, Any] = Field(default_factory=dict)


class Repair(BaseModel):
    action: str  # relax | request_exception | extend_horizon
    target: str  # group id or "horizon"
    detail: str
    verified: bool  # re-solved and found feasible


class Infeasibility(BaseModel):
    student_id: str
    goal_ids: list[str]
    status: str  # INFEASIBLE | UNKNOWN (no answer within the deterministic time limit)
    conflict: list[ConflictItem]  # a minimal set: drop any one and the rest can be satisfied
    repairs: list[Repair]
    summary: str  # deterministic text built from the structured data

    def canonical(self) -> str:
        return canonical_json(self.model_dump(mode="json"))


class Violation(BaseModel):
    kind: str
    detail: str
    term: int | None = None
    course_code: str | None = None


def canonical_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
