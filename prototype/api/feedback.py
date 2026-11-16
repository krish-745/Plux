"""S5: "Was this change right? Yes / Not this", one tap, a reason if she wants to give one.

Stored with the plan version in p1_change_feedback. The admin journey reads it from GET /api/admin/feedback
and from each change card's `feedback` field. "Changes accepted" is yes / (yes + not this) (M-10).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from prototype.api import db

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_change_feedback (
  student_id text NOT NULL,
  version int NOT NULL,           -- the plan version the change card was about
  verdict text NOT NULL,          -- yes | not_this
  reason text,                    -- optional, in her words
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, version)
);
"""

# every string this surface shows, in one place (web reads them from the API)
COPY = {"ask": "Was this change right?", "yes": "Yes", "not_this": "Not this",
        "thanks_yes": "Thanks. We'll keep going like this.",
        "thanks_not_this": "Thanks. We've noted this one wasn't right.",
        "reason_label": "Anything to add? (optional)"}

router = APIRouter()


def get(sid: str, version: int) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT verdict, reason FROM p1_change_feedback WHERE student_id=%s AND version=%s", (sid, version))
        r = cur.fetchone()
    return dict(r) if r else None


def summary(sid: str | None = None) -> dict:
    with db.cursor() as cur:
        cur.execute("SELECT verdict, count(*) n FROM p1_change_feedback WHERE (%s::text IS NULL OR student_id=%s) "
                    "GROUP BY verdict", (sid, sid))
        n = {r["verdict"]: r["n"] for r in cur.fetchall()}
    yes, no = n.get("yes", 0), n.get("not_this", 0)
    return {"yes": yes, "not_this": no, "answered": yes + no,
            "changes_accepted": round(yes / (yes + no), 3) if yes + no else None}


class Verdict(BaseModel):
    verdict: str = Field(pattern="^(yes|not_this)$")
    reason: str | None = Field(None, max_length=500)


@router.post("/api/students/{sid}/changes/{version}/feedback")
def give(sid: str, version: int, body: Verdict) -> dict:
    from prototype.api.engine import world

    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    v, _ = w.latest(sid)
    if version < 1 or version > v:
        raise HTTPException(404, "no such version")
    if version == 1:
        raise HTTPException(422, "the first plan isn't a change")  # nothing to rate yet
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_change_feedback (student_id, version, verdict, reason) VALUES (%s,%s,%s,%s) "
            "ON CONFLICT (student_id, version) DO UPDATE SET verdict=EXCLUDED.verdict, reason=EXCLUDED.reason, "
            "updated_at=now()", (sid, version, body.verdict, (body.reason or "").strip() or None))
    return {"ok": True, "feedback": get(sid, version), "accepted": summary(sid)}


@router.get("/api/admin/feedback")
def admin_feedback(student_id: str | None = None) -> dict:
    """What the admin journey reads: every tap with its version, newest first, and the changes-accepted count."""
    with db.cursor() as cur:
        cur.execute("SELECT student_id, version, verdict, reason, updated_at FROM p1_change_feedback "
                    "WHERE (%s::text IS NULL OR student_id=%s) ORDER BY updated_at DESC LIMIT 500",
                    (student_id, student_id))
        rows = [dict(r) for r in cur.fetchall()]
    return {"summary": summary(student_id), "rows": rows}
