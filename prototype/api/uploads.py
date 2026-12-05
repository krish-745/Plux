"""Consent-gated, local-only student note uploads for the Notebook experiment."""

from __future__ import annotations

import base64
import os
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from prototype.api import db, notebook
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/notebook", tags=["notebook-uploads"])
MAX_UPLOAD_BYTES = 192 * 1024  # leave multipart framing room under main.py's 256 KiB request cap
TEXT_TYPES = {"text/plain", "text/markdown"}
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}


NO_IMAGE_READING = "This model can't read images; upload typed notes or a text PDF."


NO_MODEL = "No model is configured, so photos can't be read yet."


def _read_photo(raw: bytes, media_type: str = "image/png") -> tuple[str, str | None]:
    """(text, message) for a photo of notes, read by the ingest page reader. Never raises. The image is resized and
    bomb-checked when Pillow is installed; without it the original bytes go with their own media type. The text is kept
    as the student's note only; it never feeds mastery, proof or the plan."""
    try:
        from kb.ingest import model, read
    except Exception:  # noqa: BLE001
        return "", NO_IMAGE_READING
    if not os.environ.get("LLM_MODEL"):
        return "", NO_MODEL
    try:
        try:
            raw, media_type = read.image_png(raw), "image/png"
        except ImportError:
            pass  # no Pillow in this image: send the upload as it is
        b64 = base64.b64encode(raw).decode("ascii")
        out = model.complete([{"role": "user", "content": [
            {"type": "text", "text": read.OCR_PROMPT},
            {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64}"}}]}], 4000)
        return (out.get("text") or "").strip(), None
    except read.Unreadable as e:
        return "", str(e)
    except Exception:  # noqa: BLE001  the model call failed or can't see images
        return "", NO_IMAGE_READING


class Consent(BaseModel):
    consented: bool


def _sid(sid: str) -> str:
    if sid not in world().student_ids:
        raise HTTPException(404, "unknown student")
    return sid


def _schema(cur) -> None:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS p1_notebook_upload_consents (
            student_id text PRIMARY KEY,
            consented boolean NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)


@router.post("/consent")
def record_consent(sid: str, body: Consent) -> dict:
    sid = _sid(sid)
    with db.cursor() as cur:
        _schema(cur)
        cur.execute("""INSERT INTO p1_notebook_upload_consents(student_id, consented) VALUES (%s,%s)
                       ON CONFLICT(student_id) DO UPDATE SET consented=EXCLUDED.consented, updated_at=now()""",
                    (sid, body.consented))
    return {"consented": body.consented}


@router.post("/uploads", status_code=201)
async def upload(sid: str, file: UploadFile = File(...)) -> dict:
    sid = _sid(sid)
    with db.cursor() as cur:
        _schema(cur)
        cur.execute("SELECT consented FROM p1_notebook_upload_consents WHERE student_id=%s", (sid,))
        row = cur.fetchone()
    if row is None or not row["consented"]:
        raise HTTPException(428, {"code": "note_upload_consent_required"})

    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, {"code": "note_upload_too_large", "max_bytes": MAX_UPLOAD_BYTES})
    media_type = (file.content_type or "").split(";", 1)[0].lower()
    if media_type not in TEXT_TYPES | IMAGE_TYPES:
        raise HTTPException(415, {"code": "note_upload_type_unsupported"})
    try:
        text = raw.decode("utf-8") if media_type in TEXT_TYPES else ""
    except UnicodeDecodeError:
        raise HTTPException(422, {"code": "note_upload_text_not_utf8"}) from None
    message = None
    if media_type in IMAGE_TYPES:
        text, message = await run_in_threadpool(_read_photo, raw, media_type)
    source_id = "upload:" + uuid4().hex
    block = notebook.BlockSave(
        kind="text",
        source_id=source_id,
        author="student",
        content={
            "text": text,
            "filename": file.filename or "upload",
            "media_type": media_type,
            "data_base64": base64.b64encode(raw).decode("ascii"),
        },
    )
    saved = notebook.save(sid, block)
    return {"id": str(saved["block_id"]), "filename": file.filename, "media_type": media_type,
            "text": text, "message": message, "created_at": saved["created_at"].isoformat()}


@router.get("/uploads")
def list_uploads(sid: str) -> list[dict]:
    sid = _sid(sid)
    with db.cursor() as cur:
        _schema(cur)
    rows = notebook.blocks(sid)
    return [
        {"id": str(r["block_id"]), "filename": r["content"].get("filename"),
         "media_type": r["content"].get("media_type"), "text": r["content"].get("text", ""),
         "created_at": r["created_at"].isoformat()}
        for r in rows if (r.get("source_id") or "").startswith("upload:")
    ]
