"""Student-scoped projects and immutable practice report cards."""

from contextlib import asynccontextmanager
import time
from typing import Annotated
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import APIRouter, HTTPException, Query
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints

from experiments.prototype_1_3.orchestrator import PlanInvalid
from prototype.api import db, notebook, source_material
from prototype.api.engine import world
from prototype.api.gate_mock import _student
from prototype.api.quant_mock import Quote, _scenarios
from prototype.api.studio.quant import MARKET_SECONDS, market_mastery_checks, market_state, proof_report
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
);
ALTER TABLE p1_studio_projects ADD COLUMN IF NOT EXISTS market_state jsonb;
"""


@asynccontextmanager
async def _startup(_app):
    with db.connect(autocommit=False) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('p1_studio_projects'))")
        conn.execute(SCHEMA)
    yield


router = APIRouter(prefix="/api/students/{sid}/studio", tags=["studio"], lifespan=_startup)
_clock = time.time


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


def _project(conn, sid: str, project_id: UUID, *, lock=False, market=False) -> dict:
    fields = "id, task_id, title, created_at, submission, report" + (", market_state" if market else "")
    query = f"SELECT {fields} FROM p1_studio_projects WHERE student_id = %s AND id = %s"
    row = conn.execute(query + (" FOR UPDATE" if lock else ""), (sid, project_id)).fetchone()
    if row is None:
        raise HTTPException(404, "Studio project not found")
    return row


def _existing(project, submission):
    if project["submission"] != submission:
        raise HTTPException(409, "This project was already submitted")
    return project


def _save_report_card(conn, sid, project_id, task, report):
    """Save the code-authored card in the same transaction as project completion."""
    block_id = uuid5(NAMESPACE_URL, f"funda:studio:{project_id}")
    with conn.cursor() as cur:
        notebook._lock_student(cur, sid)
        cur.execute("""INSERT INTO p1_notebook_versions
                       (student_id, block_id, version, kind, source_id, author, content)
                       VALUES (%s, %s, 1, 'scene', %s, 'verbatim', %s) ON CONFLICT DO NOTHING""",
                    (sid, block_id, task.id, Jsonb({"title": task.title, "report": report,
                                                  "studio_project_id": str(project_id)})))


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
    if task.modality == "M22":
        return proof_report(task, body.answer, body.artefact.get("final_answer"))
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

    task = _task(row["task_id"])
    if task.modality == "M20":
        raise HTTPException(409, "complete the market round through the quote endpoint")
    # Optional provider work must not hold a world or database lock.
    report = _report(task, body)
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
        if task.modality == "M22":
            _save_report_card(conn, sid, project_id, task, report)
        return {**current, "submission": submission, "report": report}


def _market(sid: str, project_id: UUID, quote: Quote | None = None, *, start=False) -> dict:
    with _student(sid), db.connect(autocommit=False) as conn:
        row = _project(conn, sid, project_id, lock=True, market=True)
        task = _task(row["task_id"])
        if task.modality != "M20":
            raise HTTPException(404, "Studio market project not found")
        if row["market_state"] is None and not start:
            if quote is not None:
                raise HTTPException(409, "start the market round before quoting")
            return {"status": "ready", "time_limit_s": MARKET_SECONDS,
                    "turns": _scenarios()[task.title]["turns"]}
        now = _clock()
        saved = row["market_state"] or {"started_at": now, "quotes": []}
        state = market_state(_scenarios()[task.title], saved, now, quote)
        report = state.get("report")
        if report is not None:
            if row["report"] is not None:
                return {**state, "report": row["report"]}
            # Serialize award attempts for different projects of the same student's scenario.
            conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"studio-market:{sid}:{task.id}",))
            checks = market_mastery_checks(report["code_checks"])
            minutes = max(0, now - saved["started_at"]) / 60
            try:
                counted = world().submit_market_assessment(sid, task.id, str(project_id), checks, minutes)
            except PlanInvalid as exc:
                raise HTTPException(503, "The market result could not be applied. Retry the final quote.") from exc
            report.update(status="Counts" if counted else "Checked", evidence_weight=int(counted))
        if row["market_state"] is None or quote is not None or report != row["report"]:
            conn.execute("UPDATE p1_studio_projects SET market_state = %s, report = %s WHERE student_id = %s AND id = %s",
                         (Jsonb(saved), Jsonb(report) if report is not None else None, sid, project_id))
        if report is not None:
            _save_report_card(conn, sid, project_id, task, report)
        return state


@router.get("/projects/{project_id}/market")
def read_market(sid: str, project_id: UUID) -> dict:
    """Read an M20 market round and its latest fills without starting its clock."""
    return _market(sid, project_id)


@router.post("/projects/{project_id}/market")
def start_market(sid: str, project_id: UUID) -> dict:
    """Start or resume an eight-minute M20 market round."""
    return _market(sid, project_id, start=True)


@router.post("/projects/{project_id}/market/quote")
def quote_market(sid: str, project_id: UUID, quote: Quote) -> dict:
    """Submit the current two-sided quote and receive fills or the final report card."""
    return _market(sid, project_id, quote)
