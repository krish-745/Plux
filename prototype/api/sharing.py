"""T178: opt-in, read-only study-day cards with opaque revocable links."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict

from prototype.api import db
from prototype.api.engine import world

router = APIRouter(tags=["sharing"])  # table p1_shares lives in db.P1_SCHEMA, so a lab reset and Forget cover it


class ShareConsent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consent: bool


def _student(sid: str) -> str:
    if sid not in world().student_ids:
        raise HTTPException(404, "unknown student")
    return sid


@router.post("/api/students/{sid}/sharing", status_code=201)
def create_share(sid: str, body: ShareConsent) -> dict:
    sid = _student(sid)
    if not body.consent:
        raise HTTPException(400, "explicit consent is required")
    token = secrets.token_urlsafe(32)
    with db.cursor() as cur:
        cur.execute("SELECT count(DISTINCT (started_at AT TIME ZONE 'UTC')::date) AS days "
                    "FROM p1_sessions WHERE student_id=%s", (sid,))
        days = int(cur.fetchone()["days"])
        cur.execute("INSERT INTO p1_shares (token, student_id, study_days) VALUES (%s,%s,%s)",
                    (token, sid, days))
    return {"token": token, "url": f"/api/share/{token}", "artifact": "study_days"}


@router.get("/api/share/{token}")
def read_share(token: str) -> dict:
    with db.cursor() as cur:
        cur.execute("SELECT study_days FROM p1_shares WHERE token=%s", (token,))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "share not found")
    return {"artifact": "study_days", "study_days": row["study_days"]}


@router.delete("/api/students/{sid}/sharing/{token}", status_code=204)
def revoke_share(sid: str, token: str) -> Response:
    sid = _student(sid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_shares WHERE student_id=%s AND token=%s RETURNING token", (sid, token))
        if cur.fetchone() is None:
            raise HTTPException(404, "share not found")
    return Response(status_code=204)
