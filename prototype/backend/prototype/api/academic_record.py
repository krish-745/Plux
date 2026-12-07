"""The record entered on You and the one edit path shared with the admin viewer."""

import logging
from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from experiments.prototype_1_3 import triggers
from experiments.prototype_1_3.academic_record import AcademicRecordConflict, AcademicRecordEntry, AcademicRecordRow
from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
from experiments.prototype_1_3.orchestrator import PlanInvalid
from prototype.api.engine import World, _log_admin, world

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/students/{sid}/record", tags=["academic record"])

CourseCode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Term = Annotated[int, Field(gt=0)]
Result = Literal["passed", "failed"]


class RecordKey(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    term: Term
    course_code: CourseCode


class RecordAdd(RecordKey):
    credits: float = Field(ge=0)
    grade_scale: float = Field(gt=0)
    grade: float = Field(ge=0)
    result: Result
    backlog: bool = False
    repeat: bool = False


class RecordEdit(RecordKey):
    expected_revision: int = Field(gt=0)
    credits: float | None = Field(default=None, ge=0)
    grade_scale: float | None = Field(default=None, gt=0)
    grade: float | None = Field(default=None, ge=0)
    result: Result | None = None
    backlog: bool | None = None
    repeat: bool | None = None


class Replan(BaseModel):
    status: Literal["replanned", "unchanged"]
    version: int


class RecordWrite(BaseModel):
    row: AcademicRecordRow
    replan: Replan


class RecordSnapshot(BaseModel):
    records: list[AcademicRecordRow]
    credits_done_by_term: dict[int, float]
    history: list[AcademicRecordRow] | None = None


def _known(w: World, sid: str) -> None:
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")


def write_record(
    w: World, sid: str, body: RecordAdd | RecordEdit, *, source: Literal["student", "transcript", "admin"],
    before_commit: Callable[[AcademicRecordRow | None, RecordWrite], None] | None = None,
) -> tuple[AcademicRecordRow | None, RecordWrite]:
    """Validate the record, replay the priors and verify the new plan in one transaction."""
    with w.lock:
        _known(w, sid)
        before = None
        if isinstance(body, RecordEdit):
            history = w.store.academic_record_history(sid, body.term, body.course_code)
            if not history:
                raise HTTPException(404, "No record for this term and course")
            before = history[-1]
            if before.revision != body.expected_revision:
                raise HTTPException(409, f"Current revision is {before.revision}")
            changes = body.model_dump(exclude_unset=True, exclude={"term", "course_code", "expected_revision"})
            if not changes or all(getattr(before, field) == value for field, value in changes.items()):
                raise HTTPException(422, "Send at least one changed record field")
            fields = before.model_dump(exclude={"revision", "student_id"}) | changes
        else:
            fields = body.model_dump()
        try:
            entry = AcademicRecordEntry(**(fields | {"source": source}))
        except ValidationError as exc:
            error = exc.errors()[0]
            field = ".".join(str(part) for part in error["loc"])
            detail = f"{field}: {error['msg']}" if field else error["msg"]
            raise HTTPException(422, detail) from exc

        w._at(sid)
        out = {}

        def replan(row: AcademicRecordRow) -> None:
            nonlocal saved
            trigger = triggers.T7 if source == "admin" else triggers.T5
            out.update(w.buddy._replan_macro(
                sid, trigger, f"{source} updated the academic record for {entry.course_code}", commit=False
            ))
            saved = RecordWrite(
                row=row, replan=Replan(status="replanned" if out["changed"] else "unchanged", version=out["version"])
            )
            if before_commit is not None:
                before_commit(before, saved)

        saved: RecordWrite | None = None
        try:
            if isinstance(body, RecordEdit):
                w.store.edit_academic_record(sid, entry, expected_revision=body.expected_revision, before_commit=replan)
            else:
                w.store.add_academic_record(sid, entry, before_commit=replan)
        except AcademicRecordConflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except (PlanInvalid, RulesInfeasible) as exc:
            w.store.forget_cached(sid)
            raise HTTPException(422, "The record change could not produce a valid plan") from exc
        except PlanningTimeout as exc:
            w.store.forget_cached(sid)
            raise HTTPException(503, "The plan could not be checked in time. Try again.") from exc
        except Exception:
            w.store.forget_cached(sid)
            raise

        try:  # the core loop planner re-reads the record's grades (core_loop_planner.sync_student) on its next week
            from prototype.api import core_loop_planner

            core_loop_planner.forget(sid)
        except Exception:  # noqa: BLE001
            log.warning("core loop: could not refresh after a record change", exc_info=True)
        if source == "admin":
            _log_admin(w, sid, out)
        assert saved is not None
        return before, saved


@router.get("", response_model_exclude_none=True)
def read_record(
    sid: str, term: Annotated[Term | None, Query()] = None, course_code: Annotated[CourseCode | None, Query()] = None,
) -> RecordSnapshot:
    from prototype.api.admin_edit import sync_record_edits

    if (term is None) != (course_code is None):
        raise HTTPException(422, "Send both term and course_code to read revision history")
    w = world()
    _known(w, sid)
    sync_record_edits(w, sid)
    with w.lock:
        return RecordSnapshot(
            records=w.store.latest_academic_record(sid),
            credits_done_by_term=w.profile(sid).credits_done_by_term,
            history=w.store.academic_record_history(sid, term, course_code) if term is not None else None,
        )


@router.post("", status_code=201)
def add_record(sid: str, body: RecordAdd) -> RecordWrite:
    return write_record(world(), sid, body, source="student")[1]


@router.patch("")
def edit_record(sid: str, body: RecordEdit) -> RecordWrite:
    return write_record(world(), sid, body, source="student")[1]
