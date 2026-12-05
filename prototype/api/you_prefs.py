"""What the student says about themselves on the You page, kept on the server (You v1, Settings and What I think).

Two small things, both the student's own words and never mastery: how Plux talks to them (language, tone, how long it
thinks, which model, whether it brings old things back up), and the beliefs
they dispute ("That's wrong, I know this"). A dispute sits beside Plux's belief and changes nothing in the engine:
levels, evidence and mastery stay algorithmic and only a check moves them. Reads and writes are per student."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from prototype.api import db
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/you", tags=["you"])

LANGS = ("English", "Hinglish", "Hindi")
TONES = ("Warm", "Crisp", "Strict")
EFFORTS = ("Quick", "Balanced", "Deep")
PICK_UPS = ("On", "Fewer", "Off")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_you_settings (
  student_id       text PRIMARY KEY,
  lang             text,
  tone             text,
  effort           text,
  model            text,
  pick_ups         text,
  updated_at       timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE p1_you_settings ADD COLUMN IF NOT EXISTS lang text;
ALTER TABLE p1_you_settings ADD COLUMN IF NOT EXISTS tone text;
ALTER TABLE p1_you_settings ADD COLUMN IF NOT EXISTS effort text;
ALTER TABLE p1_you_settings ADD COLUMN IF NOT EXISTS model text;
ALTER TABLE p1_you_settings ADD COLUMN IF NOT EXISTS pick_ups text;
CREATE TABLE IF NOT EXISTS p1_you_disputes (
  student_id text NOT NULL,
  topic      text NOT NULL,
  yours      text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, topic)
);
"""

_COLS = ("lang", "tone", "effort", "model", "pick_ups")


def _sid(sid: str) -> str:
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return sid


def _ensure(cur) -> None:
    cur.execute(SCHEMA)


def _settings(sid: str) -> dict:
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("SELECT lang, tone, effort, model, pick_ups FROM p1_you_settings WHERE student_id=%s", (sid,))
        row = cur.fetchone()
    row = row or {}
    out = {c: row.get(c) for c in _COLS}
    return out


class SettingsIn(BaseModel):
    lang: str | None = None
    tone: str | None = None
    effort: str | None = None
    model: str | None = Field(default=None, max_length=120)
    pick_ups: str | None = None


def _check(name: str, value: str | None, allowed: tuple[str, ...]) -> None:
    if value is not None and value not in allowed:
        raise HTTPException(422, f"{name} must be one of {', '.join(allowed)}")


@router.get("/settings")
def get_settings(sid: str) -> dict:
    return _settings(_sid(sid))


@router.put("/settings")
def put_settings(sid: str, body: SettingsIn) -> dict:
    sid = _sid(sid)
    _check("lang", body.lang, LANGS)
    _check("tone", body.tone, TONES)
    _check("effort", body.effort, EFFORTS)
    _check("pick_ups", body.pick_ups, PICK_UPS)
    given = {k: v for k, v in body.model_dump().items() if v is not None}
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("INSERT INTO p1_you_settings (student_id) VALUES (%s) ON CONFLICT (student_id) DO NOTHING", (sid,))
        for k, v in given.items():  # k is one of _COLS (a model field), never user text
            cur.execute(f"UPDATE p1_you_settings SET {k}=%s, updated_at=now() WHERE student_id=%s", (v, sid))
    return {"ok": True, **_settings(sid)}


class DisputeIn(BaseModel):
    yours: str = Field(default="I know this", min_length=1, max_length=300)


@router.get("/disputes")
def get_disputes(sid: str) -> dict:
    sid = _sid(sid)
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("SELECT topic, yours, created_at FROM p1_you_disputes WHERE student_id=%s ORDER BY created_at", (sid,))
        rows = list(cur.fetchall())
    return {"disputes": [{"topic": r["topic"], "yours": r["yours"], "on": r["created_at"].isoformat()} for r in rows]}


@router.put("/disputes/{topic}")
def put_dispute(sid: str, topic: str, body: DisputeIn) -> dict:
    sid = _sid(sid)
    if len(topic) > 120:
        raise HTTPException(422, "topic id too long")
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("INSERT INTO p1_you_disputes (student_id, topic, yours) VALUES (%s,%s,%s) "
                    "ON CONFLICT (student_id, topic) DO UPDATE SET yours=EXCLUDED.yours, created_at=now()",
                    (sid, topic, body.yours))
    return {"ok": True, "topic": topic, "yours": body.yours}


@router.delete("/disputes/{topic}")
def delete_dispute(sid: str, topic: str) -> dict:
    sid = _sid(sid)
    with db.cursor() as cur:
        _ensure(cur)
        cur.execute("DELETE FROM p1_you_disputes WHERE student_id=%s AND topic=%s", (sid, topic))
    return {"ok": True, "topic": topic}
