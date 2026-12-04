"""Strict shapes for everything the LLM may return, plus the request shapes built from them."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator


class RuleKind(StrEnum):
    max_credits_per_term = "max_credits_per_term"
    min_credits_per_term = "min_credits_per_term"
    max_courses_per_term = "max_courses_per_term"
    max_weekly_hours = "max_weekly_hours"
    no_class_before = "no_class_before"  # hour: no class starting before this hour
    no_class_after = "no_class_after"  # hour: no class ending after this hour
    no_class_on_day = "no_class_on_day"
    avoid_course = "avoid_course"
    require_course = "require_course"
    max_online_credits = "max_online_credits"


VALUE_KINDS = {
    RuleKind.max_credits_per_term, RuleKind.min_credits_per_term, RuleKind.max_courses_per_term,
    RuleKind.max_weekly_hours, RuleKind.max_online_credits,
}
HOUR_KINDS = {RuleKind.no_class_before, RuleKind.no_class_after}
COURSE_KINDS = {RuleKind.avoid_course, RuleKind.require_course}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
FORMATS = ["lecture", "lab", "project", "online"]


class RuleSpec(BaseModel):
    """One rule. Exactly the fields its kind needs are set; the rest are null."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: RuleKind
    value: int | None = Field(default=None, ge=0, le=60)
    hour: int | None = Field(default=None, ge=0, le=23)
    day: str | None = None
    course_code: str | None = None

    @model_validator(mode="after")
    def _params_match_kind(self) -> RuleSpec:
        need = {
            "value": self.kind in VALUE_KINDS,
            "hour": self.kind in HOUR_KINDS,
            "day": self.kind == RuleKind.no_class_on_day,
            "course_code": self.kind in COURSE_KINDS,
        }
        for name, required in need.items():
            present = getattr(self, name) is not None
            if required and not present:
                raise ValueError(f"{self.kind} needs {name}")
            if present and not required:
                raise ValueError(f"{self.kind} takes no {name}")
        if self.day is not None and self.day not in DAYS:
            raise ValueError(f"unknown day {self.day}")
        return self

    @field_validator("course_code")
    @classmethod
    def _known_code(cls, v: str | None, info: ValidationInfo) -> str | None:
        allowed = (info.context or {}).get("course_codes")
        if v is not None and allowed is not None and v not in allowed:
            raise ValueError(f"course {v} is not in the catalogue")
        return v

    def params(self) -> dict[str, Any]:
        return {k: v for k, v in self.model_dump(exclude={"kind"}).items() if v is not None}

    @classmethod
    def from_rule(cls, kind: str, params: dict[str, Any]) -> RuleSpec:
        return cls(kind=RuleKind(kind), **params)


class GoalSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal_ids: list[str] = Field(min_length=1, max_length=3)
    horizon_terms: int = Field(default=4, ge=1, le=8)
    focus_skill_ids: list[str] = Field(default_factory=list)
    preferred_formats: list[str] = Field(default_factory=list)

    @field_validator("goal_ids")
    @classmethod
    def _known_goals(cls, v: list[str], info: ValidationInfo) -> list[str]:
        allowed = (info.context or {}).get("goal_ids")
        if allowed is not None:
            bad = [g for g in v if g not in allowed]
            if bad:
                raise ValueError(f"unknown goal ids {bad}")
        return sorted(dict.fromkeys(v))

    @field_validator("focus_skill_ids")
    @classmethod
    def _known_skills(cls, v: list[str], info: ValidationInfo) -> list[str]:
        allowed = (info.context or {}).get("skill_ids")
        if allowed is not None:
            bad = [s for s in v if s not in allowed]
            if bad:
                raise ValueError(f"unknown skill ids {bad}")
        return sorted(dict.fromkeys(v))

    @field_validator("preferred_formats")
    @classmethod
    def _known_formats(cls, v: list[str]) -> list[str]:
        bad = [f for f in v if f not in FORMATS]
        if bad:
            raise ValueError(f"unknown formats {bad}")
        return sorted(dict.fromkeys(v))


class Clarification(BaseModel):
    question: str
    reason: str


class ParsedGoal(BaseModel):
    goal: GoalSpec | None = None
    clarification: Clarification | None = None
    parser: str  # llm | keyword


class ParsedRules(BaseModel):
    rules: list[RuleSpec] = Field(default_factory=list)
    clarification: Clarification | None = None
    parser: str
