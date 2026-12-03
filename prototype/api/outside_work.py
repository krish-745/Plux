"""Reviewer-confirmed outside work. These records feed the level view only."""

from __future__ import annotations

from datetime import datetime
from os import environ
from secrets import compare_digest
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from prototype.api import db
from prototype.api.engine import world

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_outside_vivas (
  student_id text NOT NULL,
  artefact_ref uuid NOT NULL,
  result text NOT NULL CHECK (result IN ('confirmed', 'not_yet')),
  skill_ids text[] NOT NULL CHECK (cardinality(skill_ids) > 0),
  recorded_at timestamptz NOT NULL DEFAULT statement_timestamp(),
  PRIMARY KEY (student_id, artefact_ref, result, skill_ids)
);
"""

router = APIRouter(prefix="/api/admin/students", tags=["outside-work"])
_bearer = HTTPBearer(auto_error=False)


class VivaDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["outside_viva"] = "outside_viva"
    result: Literal["confirmed", "not_yet"]
    skill_ids: list[str] = Field(min_length=1, max_length=32)
    artefact_ref: UUID


class VivaEvidence(VivaDecision):
    recorded_at: datetime


def enabled() -> bool:
    return environ.get("FUNDA_OUTSIDE_WORK") == "1"


def _require_reviewer(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    if not enabled():
        raise HTTPException(404, "outside work is disabled")
    token = environ.get("FUNDA_OUTSIDE_WORK_REVIEW_TOKEN")
    if not token:
        raise HTTPException(503, "outside work reviewer access is unconfigured")
    if not credentials or not compare_digest(token.encode(), credentials.credentials.encode()):
        raise HTTPException(401, "reviewer credentials required", headers={"WWW-Authenticate": "Bearer"})


def _check_student(w, sid: str) -> None:
    if sid not in w.student_ids:
        raise HTTPException(404, "unknown student")


@router.post("/{sid}/outside-work", dependencies=[Depends(_require_reviewer)])
def record_viva(sid: str, body: VivaDecision) -> VivaEvidence:
    w = world()
    skill_ids = sorted(set(body.skill_ids))
    with w.lock, db.cursor() as cur:
        _check_student(w, sid)
        external_targets = w.kg.ext_goal_targets.values()
        known_skills = w.kg.micro.keys() | {skill for targets in external_targets for skill in targets}
        unknown = sorted(set(skill_ids) - known_skills)
        if unknown:
            raise HTTPException(422, {"unknown_skill_ids": unknown})
        cur.execute(
            "INSERT INTO p1_outside_vivas (student_id, artefact_ref, result, skill_ids) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT (student_id, artefact_ref, result, skill_ids) "
            "DO UPDATE SET recorded_at=p1_outside_vivas.recorded_at RETURNING recorded_at",
            (sid, body.artefact_ref, body.result, skill_ids),
        )
        return VivaEvidence(**body.model_dump(exclude={"skill_ids"}), skill_ids=skill_ids,
                            recorded_at=cur.fetchone()["recorded_at"])


@router.delete("/{sid}/outside-work/{artefact_ref}", status_code=204, dependencies=[Depends(_require_reviewer)])
def forget_viva(sid: str, artefact_ref: UUID) -> Response:
    w = world()
    with w.lock, db.cursor() as cur:
        _check_student(w, sid)
        cur.execute("DELETE FROM p1_outside_vivas WHERE student_id=%s AND artefact_ref=%s", (sid, artefact_ref))
    return Response(status_code=204)


def confirmed_skills(sid: str) -> set[str]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT unnest(skill_ids) AS skill FROM p1_outside_vivas "
            "WHERE student_id=%s AND result='confirmed'",
            (sid,),
        )
        return {row["skill"] for row in cur.fetchall()}


def evidence(sid: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute(
            "SELECT artefact_ref, result, skill_ids, recorded_at FROM p1_outside_vivas "
            "WHERE student_id=%s ORDER BY recorded_at, artefact_ref, result, skill_ids",
            (sid,),
        )
        return [VivaEvidence(**row).model_dump(mode="json") for row in cur.fetchall()]
