"""OUT-04 return checks record graded evidence for an outside step."""

from __future__ import annotations

import hashlib
import json
import math
from contextlib import contextmanager
from typing import Annotated, Iterable, Iterator, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg import Cursor
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from prototype.api import db, flags, grading, kg_read, progress, retrieve
from prototype.api.engine import World, world

router = APIRouter()
CHECK_GOALS = {
    "GOAL_FOUNDER": "founder",
    "GOAL_DESIGNER": "design",
    "GOAL_SDE": "cs",
    "GOAL_AI": "cs",
    "GOAL_GATE_CS": "cs",
    "GOAL_QUANT": "cs",
    "GOAL_HIGHER_STUDIES": "cs",  # goal_ms lives in the cs graph (matches retrieve.ENGINE_GOALS)
    "GOAL_FINANCE": "cs",  # no finance node; retrieve maps it to goal_quant, a cs-graph goal
    "GOAL_CIVIL_SERVICES": "upsc",
}
CANDIDATE_LIMIT = 40

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_outside_checks (
  student_id text NOT NULL,
  skill text NOT NULL,
  item_id text NOT NULL,
  attempt_id uuid NOT NULL UNIQUE,
  item_hash text NOT NULL,
  correct boolean,
  graded_day double precision,
  PRIMARY KEY (student_id, item_id),
  CHECK ((correct IS NULL) = (graded_day IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_outside_checks_open_or_passed
  ON p1_outside_checks (student_id, skill) WHERE correct IS DISTINCT FROM FALSE;
"""


class CheckQuestion(BaseModel):
    format: Literal["mcq", "msq", "numeric"]
    text: str
    stem: str | None
    options: list[str] | None
    sources: list[dict]


class IssuedCheck(BaseModel):
    status: Literal["question"] = "question"
    attempt_id: UUID
    question: CheckQuestion


class CheckResult(BaseModel):
    attempt_id: UUID
    correct: bool
    checked: bool


class CompletedCheck(BaseModel):
    status: Literal["checked"] = "checked"
    result: CheckResult


class UnavailableCheck(BaseModel):
    status: Literal["unavailable"] = "unavailable"


CheckState = Annotated[IssuedCheck | CompletedCheck | UnavailableCheck, Field(discriminator="status")]
ResponseValue = (
    StrictInt
    | Annotated[list[StrictInt], Field(max_length=8)]
    | Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
)


class CheckAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID
    response: ResponseValue


def offered_graph(w: World, sid: str, skill: str) -> str:
    """Check the student's chosen goal and the exact outside steps the planner offered."""
    if sid not in w.student_ids:
        raise HTTPException(404, "unknown student")
    goal = w.profile(sid).goal_id
    graph = retrieve.goal_graph(goal)
    _, plan = w.latest(sid)
    offered = plan["week"].get("self_study", [])
    if (graph is None or graph != CHECK_GOALS.get(goal) or skill not in w.kg.ext_goal_targets.get(goal, {})
            or not any(s["skill"] == skill for s in offered)):
        raise HTTPException(404, "that isn't an outside step in your plan")
    return graph


@contextmanager
def _attempts(sid: str, skill: str) -> Iterator[tuple[World, str, Cursor]]:
    w = world()
    # Serialize against a concurrent goal change/reset and avoid reusing a question across this student's steps.
    with w.lock, db.cursor() as cur, cur.connection.transaction():
        graph = offered_graph(w, sid, skill)
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"outside:{sid}",))
        yield w, graph, cur


CheckItem = tuple[CheckQuestion, grading.Key, str]


def check_key(key: grading.Key) -> bool:
    return key.gradable and (key.format != "numeric" or (
        isinstance(key.correct, float) and math.isfinite(key.correct)
    ))


def _item(item_id: str) -> CheckItem | None:
    stored = kg_read.key_for(item_id)
    if not stored or not check_key(stored[0]):
        return None
    pub = kg_read.item_public(item_id)
    if not pub:
        return None
    key, row = stored
    # The response excludes underlying IDs accepted by the practice hint and reveal routes.
    question = CheckQuestion(**pub)
    item_hash = hashlib.sha256(json.dumps(
        [question.format, question.text, question.stem, question.options, row["answer"]],
        ensure_ascii=False,
    ).encode()).hexdigest()
    return question, key, item_hash


def _eligible(graph: str, skill: str, sid: str, *, item_id: str | None = None,
              exclude: Iterable[str] = ()) -> list[dict]:
    return retrieve.questions_for(
        graph, skill, return_check=True, item_id=item_id, with_sources=False,
        exclude=sorted(set(exclude) | flags.held_questions(sid)), limit=1 if item_id else CANDIDATE_LIMIT,
    )


def _active_item(graph: str, skill: str, sid: str, row: dict) -> CheckItem | None:
    item_id = row["item_id"]
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM p1_shown WHERE student_id = %s AND question_id = %s LIMIT 1", (sid, item_id))
        if cur.fetchone():
            return None
    item = _item(item_id) if _eligible(graph, skill, sid, item_id=item_id) else None
    return item if item and item[2] == row["item_hash"] else None


def available_skills(w: World, sid: str, steps: list[dict]) -> set[str]:
    """Return the offered steps for which the check endpoint can currently serve a result."""
    goal = w.profile(sid).goal_id
    graph = CHECK_GOALS.get(goal)
    targets = w.kg.ext_goal_targets.get(goal, {})
    skills = [step["skill"] for step in steps if step["skill"] in targets]
    if not skills or graph is None or graph != retrieve.goal_graph(goal):
        return set()

    with db.cursor() as cur:
        cur.execute(
            "SELECT skill, item_id, item_hash, correct FROM p1_outside_checks WHERE student_id = %s", (sid,),
        )
        attempts = cur.fetchall()
        cur.execute("SELECT question_id FROM p1_shown WHERE student_id = %s", (sid,))
        shown = {row["question_id"] for row in cur.fetchall()}
    used = {row["item_id"] for row in attempts}
    active = {row["skill"]: row for row in attempts if row["correct"] is not False}
    available = set()
    for skill in skills:
        current = active.get(skill)
        if current and (current["correct"] or _active_item(graph, skill, sid, current)):
            available.add(skill)
            continue
        # Starting a replacement first deletes the stale pending attempt.
        excluded = used - {current["item_id"]} if current else used
        if any(
            check_key(stored[0])
            for candidate in _eligible(graph, skill, sid, exclude=excluded | shown)
            if (stored := kg_read.key_for(candidate["id"])) is not None
        ):
            available.add(skill)
    return available


def _result(row: dict) -> CheckResult:
    return CheckResult(attempt_id=row["attempt_id"], correct=row["correct"], checked=row["correct"])


@router.post("/api/students/{sid}/outside/{skill}/check")
def start_check(sid: str, skill: str) -> CheckState:
    """Record the outside claim, then issue or resume a two-minute return check."""
    with _attempts(sid, skill) as (w, graph, cur):
        progress.set_outside(sid, skill, True, w.clock(sid))
        cur.execute(
            "SELECT * FROM p1_outside_checks WHERE student_id = %s AND skill = %s AND correct IS DISTINCT FROM FALSE",
            (sid, skill),
        )
        current = cur.fetchone()
        if current is not None:
            if current["correct"]:
                return CompletedCheck(result=_result(current))
            item = _active_item(graph, skill, sid, current)
            if item:
                return IssuedCheck(attempt_id=current["attempt_id"], question=item[0])
            cur.execute("DELETE FROM p1_outside_checks WHERE attempt_id = %s", (current["attempt_id"],))

        cur.execute(
            "SELECT item_id FROM p1_outside_checks WHERE student_id = %s "
            "UNION SELECT question_id FROM p1_shown WHERE student_id = %s",
            (sid, sid),
        )
        used = [r["item_id"] for r in cur.fetchall()]
        for candidate in _eligible(graph, skill, sid, exclude=used):
            item_id = candidate["id"]
            item = _item(item_id)
            if item:
                question, _, item_hash = item
                token = uuid4()
                cur.execute(
                    "INSERT INTO p1_outside_checks (student_id, skill, item_id, attempt_id, item_hash) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (sid, skill, item_id, token, item_hash),
                )
                return IssuedCheck(attempt_id=token, question=question)
        return UnavailableCheck()


@router.post("/api/students/{sid}/outside/{skill}/check/answer")
def answer_check(sid: str, skill: str, body: CheckAnswer) -> CheckResult:
    with _attempts(sid, skill) as (w, graph, cur):
        cur.execute(
            "SELECT * FROM p1_outside_checks WHERE student_id = %s AND skill = %s AND attempt_id = %s",
            (sid, skill, body.attempt_id),
        )
        current = cur.fetchone()
        if current is None:
            raise HTTPException(404, "no such return check")
        if current["correct"] is not None:
            return _result(current)
        item = _active_item(graph, skill, sid, current)
        if item is None:
            raise HTTPException(409, "this check has changed; open the outside check again")
        question, key, _ = item
        response = body.response
        n = len(question.options or [])
        valid = {
            "mcq": isinstance(response, int) and 0 <= response < n,
            "msq": isinstance(response, list) and all(0 <= i < n for i in response),
            "numeric": isinstance(response, (str, int)) and grading.is_numeric_response(str(response)),
        }[question.format]
        if not valid:
            raise HTTPException(422, "answer in the format requested by this check")
        correct = grading.grade(key, response)
        if correct is None:
            raise HTTPException(409, "this check cannot be graded")
        cur.execute(
            "UPDATE p1_outside_checks SET correct = %s, graded_day = %s WHERE attempt_id = %s RETURNING *",
            (correct, w.clock(sid), body.attempt_id),
        )
        return _result(cur.fetchone())
