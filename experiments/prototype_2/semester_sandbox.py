"""Local test UI for the Prototype 2 semester planner."""

from datetime import timedelta
from pathlib import Path
from typing import Literal
from uuid import uuid4

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from experiments.prototype_2 import store
from experiments.prototype_2.calendar_plan import CalendarOptions
from experiments.prototype_2.engine import Engine
from experiments.prototype_2.onboarding import Onboarding
from experiments.prototype_2.prior import CourseGrade
from experiments.prototype_2.semester import SemesterConstraints

app = FastAPI(title="Semester planner sandbox")


class RepeatResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    course: str
    term: int = Field(ge=1)
    route: Literal["regular", "summer"]
    passed: bool
    next_semester: int = Field(ge=1)
    grade: float | None = Field(default=None, ge=0, le=1)


class PlanScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    programme: str
    semester: int = Field(ge=1)
    at: AwareDatetime
    goals: list[tuple[str, bool]] = Field(default_factory=list)
    claims: dict[str, str] = Field(default_factory=dict)
    not_passed: list[str] = Field(default_factory=list)
    grades: list[CourseGrade] = Field(default_factory=list)
    semester_plan: SemesterConstraints = Field(default_factory=SemesterConstraints)
    academic_calendar: CalendarOptions = Field(default_factory=CalendarOptions)
    placements: dict[str, int] = Field(default_factory=dict)
    repeat_result: RepeatResult | None = None


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(Path(__file__).with_suffix(".html"), media_type="text/html")


@app.post("/plan")
def build_plan(scenario: PlanScenario):
    student = f"semester-sandbox-{uuid4()}"
    try:
        url = store.database_url()
    except RuntimeError as exc:
        raise HTTPException(503, "Set DATABASE_URL to the Prototype 2 database and restart the sandbox.") from exc
    try:
        with psycopg.connect(url, connect_timeout=4) as conn:
            onboarding = Onboarding(Engine(conn))
            with conn.transaction(force_rollback=True):
                onboarding.save_facts(
                    student, scenario.at, programme=scenario.programme, semester=scenario.semester,
                    goals=scenario.goals, claims=scenario.claims, not_passed=scenario.not_passed,
                    grades=scenario.grades,
                    constraints={
                        "semester_plan": scenario.semester_plan.model_dump(mode="json", exclude_unset=True),
                        "academic_calendar": scenario.academic_calendar.model_dump(mode="json", exclude_unset=True),
                    },
                )
                plan = onboarding.semester_plan(student, scenario.at, placements=scenario.placements)
                if scenario.repeat_result is None:
                    return {"plan": plan}
                revised = onboarding.record_repeat_result(
                    student, scenario.at + timedelta(seconds=1), **scenario.repeat_result.model_dump()
                )
                return {"plan": revised, "before_repeat": plan}
    except (psycopg.OperationalError, psycopg.errors.UndefinedTable) as exc:
        raise HTTPException(503, "Connect to Prototype 2 Postgres with its curriculum loaded and try again.") from exc
    except psycopg.errors.CheckViolation as exc:
        raise HTTPException(422, exc.diag.message_primary) from exc
    except (KeyError, ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc)) from exc
