"""T205 routes: upload a transcript to get proposed rows, then Confirm to save them. Upload never saves anything.

The uploaded file is only held in memory for the read and closed in `finally`; only confirmed rows are kept.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from prototype.api.academic_record import RecordAdd, RecordEdit, RecordWrite, _known, write_record
from prototype.api.engine import world
from prototype.api.transcript_read import ReadResult, read_transcript

router = APIRouter(prefix="/api/students/{sid}/record", tags=["academic record"])

MAX_BYTES = 15 * 1024 * 1024
ACCEPTED = {"application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic"}
CONSENT_LINE = "Your transcript goes to the AI model to be read. It is not stored."


class ConfirmRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    term: int = Field(gt=0)
    course_code: str = Field(min_length=1)
    credits: float = Field(ge=0)
    grade_points: float | None = Field(default=None, ge=0, le=10)
    result: Literal["pass", "fail", "backlog", "repeat"]


class ConfirmBody(BaseModel):
    rows: list[ConfirmRow] = Field(min_length=1)


class ConfirmOut(BaseModel):
    saved: list[RecordWrite]
    skipped: list[dict]


async def _consume(file: UploadFile) -> bytes:
    """Read the upload and close it at once, so no copy is left behind (a large upload spools to a temp file)."""
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()
    return data


@router.post("/upload", response_model_exclude_none=True)
async def upload(
    sid: str,
    file: Annotated[UploadFile, File()],
    consent: Annotated[bool, Form()] = False,
    current_semester: Annotated[int | None, Form(gt=0)] = None,
) -> dict:
    """Read the file into proposed rows with a confidence each, plus the semesters still missing. Saves nothing."""
    _known(world(), sid)
    if not consent:
        await file.close()
        raise HTTPException(428, CONSENT_LINE)
    mime = file.content_type
    data = await _consume(file)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "That file is over 15 MB. Try a smaller photo or the PDF.")
    if mime not in ACCEPTED and data[:5] != b"%PDF-":
        raise HTTPException(415, "Upload a PDF or a photo (JPEG, PNG, WebP).")
    result: ReadResult = read_transcript(data, mime, current_semester=current_semester)
    del data
    return result.to_dict()


def _entry(row: ConfirmRow) -> dict:
    passed = row.result == "pass"
    return {
        "term": row.term, "course_code": row.course_code.strip().upper(), "credits": row.credits,
        "grade_scale": 10.0, "grade": row.grade_points, "result": "passed" if passed else "failed",
        "backlog": row.result == "backlog", "repeat": row.result == "repeat",
    }


@router.post("/confirm")
def confirm(sid: str, body: ConfirmBody) -> ConfirmOut:
    """Save the rows the student checked, with source "transcript". A row that exists becomes a new revision."""
    w = world()
    _known(w, sid)
    saved, skipped = [], []
    for row in body.rows:
        if row.grade_points is None:
            # Pass/no-pass courses (NSS, NCC) carry no grade points or credits; the plan doesn't need them.
            skipped.append({"term": row.term, "course_code": row.course_code, "reason": "no grade points"})
            continue
        fields = _entry(row)
        with w.lock:
            history = w.store.academic_record_history(sid, row.term, fields["course_code"])
        if history:
            current = history[-1]
            changes = {k: v for k, v in fields.items() if k not in ("term", "course_code") and getattr(current, k) != v}
            if not changes:
                skipped.append({"term": row.term, "course_code": fields["course_code"], "reason": "unchanged"})
                continue
            body_ = RecordEdit(term=row.term, course_code=fields["course_code"],
                               expected_revision=current.revision, **changes)
        else:
            body_ = RecordAdd(**fields)
        saved.append(write_record(w, sid, body_, source="transcript")[1])
    return ConfirmOut(saved=saved, skipped=skipped)
