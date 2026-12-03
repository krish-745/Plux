"""Student-scoped projects and immutable practice report cards."""

from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints

from prototype.api import db, source_material
from prototype.api.gate_mock import _student
from prototype.api.studio import classifier, marking
from prototype.api.studio.catalog import TASKS, Task

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_studio_projects (
    student_id text NOT NULL,
    id uuid NOT NULL,
    task_id text NOT NULL,
    title text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    submission jsonb,
    report jsonb,
    PRIMARY KEY (student_id, id)
)
"""


@asynccontextmanager
async def _startup(_app):
    with db.connect(autocommit=False) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('p1_studio_projects'))")
        conn.execute(SCHEMA)
    yield


router = APIRouter(prefix="/api/students/{sid}/studio", tags=["studio"], lifespan=_startup)


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    task_id: str = Field(max_length=120)


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    answer: str = Field(default="", max_length=24_000)
    artefact: dict[str, JsonValue] = Field(default_factory=dict)
    classify: bool = Field(default=False, strict=True)


def _task(task_id: str) -> Task:
    task = TASKS.get(task_id)
    if task is None:
        raise HTTPException(404, "Studio task not published")
    return task


def _project(conn, sid: str, project_id: UUID, *, lock=False) -> dict:
    query = "SELECT id, task_id, title, created_at, submission, report FROM p1_studio_projects WHERE student_id = %s AND id = %s"
    row = conn.execute(query + (" FOR UPDATE" if lock else ""), (sid, project_id)).fetchone()
    if row is None:
        raise HTTPException(404, "Studio project not found")
    return row


def _existing(project, submission):
    if project["submission"] != submission:
        raise HTTPException(409, "This project was already submitted")
    return project


@router.get("/tasks")
def tasks(sid: str) -> dict:
    with _student(sid):
        return {"tasks": [
            {**task.public(), **({"prep_sources": [
                {key: row[key] for key in ("source_id", "source_title", "citation", "licence", "url", "provenance")}
                for skill in task.prep_skills for row in source_material.learning_links(skill)[:2]
            ]} if task.prep_skills else {})}
            for task in TASKS.values()
        ]}


@router.get("/projects")
def projects(sid: str, limit: Annotated[int, Query(ge=1, le=100)] = 50) -> dict:
    """List project summaries, including submitted report cards for the Notebook."""
    with _student(sid), db.connect() as conn:
        rows = conn.execute(
            """SELECT id, task_id, title, created_at, report FROM p1_studio_projects
               WHERE student_id = %s ORDER BY created_at DESC, id LIMIT %s""", (sid, limit),
        ).fetchall()
    return {"projects": rows}


@router.post("/projects", status_code=201)
def create(sid: str, project: Project) -> dict:
    _task(project.task_id)
    with _student(sid), db.connect(autocommit=False) as conn:
        conn.execute(
            """INSERT INTO p1_studio_projects (student_id, id, task_id, title)
               VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING""",
            (sid, project.id, project.task_id, project.title),
        )
        row = _project(conn, sid, project.id)
        if (row["title"], row["task_id"]) != (project.title, project.task_id):
            raise HTTPException(409, "This project ID is already in use")
        return row


@router.get("/projects/{project_id}")
def get(sid: str, project_id: UUID) -> dict:
    with _student(sid), db.connect() as conn:
        return _project(conn, sid, project_id)


def _report(task: Task, body: Submission) -> dict:
    result = marking.mark(body.answer, task.reference)
    next_step = "Explain why each point matters in this case."
    if result["stuffing_capped"]:
        next_step = "Turn the listed terms into an explanation with specific examples."
    elif any(not check["passed"] for check in result["checks"]):
        next_step = "Revisit a criterion you missed and explain it in your own words."
    if task.word_limit is not None:
        word_count = len(marking.WORD.findall(body.answer))
        within_limit = word_count <= task.word_limit
        result["word_limit_check"] = {"passed": within_limit, "word_count": word_count,
                                      "limit": task.word_limit, "location": "answer"}
        if not within_limit:
            next_step = "Edit the answer to fit the word limit."
    ids = classifier.classify(body.answer, task.reference) if body.classify else None
    return {**result, "status": "Practised", "evidence_weight": 0, "classifier_ids": ids, "next_step": next_step}


@router.post("/projects/{project_id}/submit")
def submit(sid: str, project_id: UUID, body: Submission) -> dict:
    submission = body.model_dump(mode="json")
    with _student(sid), db.connect() as conn:
        row = _project(conn, sid, project_id)
    if row["report"] is not None:
        return _existing(row, submission)

    # Optional provider work must not hold a world or database lock.
    report = _report(_task(row["task_id"]), body)
    with _student(sid), db.connect(autocommit=False) as conn:
        current = _project(conn, sid, project_id, lock=True)
        if current["created_at"] != row["created_at"]:
            raise HTTPException(409, "Reload the current Studio project")
        if current["report"] is not None:
            return _existing(current, submission)
        conn.execute(
            "UPDATE p1_studio_projects SET submission = %s, report = %s WHERE student_id = %s AND id = %s",
            (Jsonb(submission), Jsonb(report), sid, project_id),
        )
        return {**current, "submission": submission, "report": report}
