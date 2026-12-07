"""Release-backed goal mocks with PostgreSQL attempts and a server clock."""

from __future__ import annotations

import time
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from bank.mocks import gre
from prototype.api import canvas_grading, db, grading, mock_bank, retrieve
from prototype.api.gate_mock import _student
from prototype.api.teaching_sources import wrong_reviews

router = APIRouter(prefix="/api/students/{sid}/mock/goals", tags=["goal mocks"])
canvas_routes = APIRouter()


class AttemptRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID


Choice = Annotated[str, StringConstraints(max_length=80, strict=True)]
FramingResponse = Annotated[
    dict[Choice, Choice | Annotated[list[Choice], Field(max_length=32)]],
    Field(max_length=32),
]


class Answer(AttemptRef):
    response: StrictInt | Annotated[list[StrictInt], Field(max_length=8)] | Choice | FramingResponse | None


class CanvasAnswer(AttemptRef):
    response: Any = None


def _now():
    return time.time()


def _seed_goal(goal: str) -> str:
    if goal == gre.GOAL:
        return goal
    mapped = retrieve.ENGINE_GOALS.get(goal)
    if mapped is None:
        raise HTTPException(404, {"goal": goal, "status": "not_published", "forms": []})
    return mapped


def _summary(form: dict) -> dict:
    return {**{key: value for key, value in form.items() if key != "section_two_variants"},
            "sections": [{key: value for key, value in section.items()
                                  if key not in ("items", "scenario_ref")} for section in form["sections"]]}


@router.get("/{goal}", description="Use GRE_QUANT for the two-section GRE Quantitative Reasoning blueprint.")
def goal_forms(sid: str, goal: str):
    with _student(sid):
        seed_goal = _seed_goal(goal)
        release = mock_bank.active_bank()
        form = _form(release, seed_goal, 0)
        summary = _summary(form)
        if form["status"] == "full":
            summary["attempt_url"] = (f"/api/students/{sid}/mock/quant/1" if seed_goal == "goal_quant"
                                      else f"/api/students/{sid}/mock/goals/{goal}/attempt")
        return {"goal": goal, "bank_release": release.version, "forms": [summary]}


def _validate(question, response):
    if response is None:
        return
    options = question["options"] or ()
    if question["format"] == "mcq":
        valid = type(response) is int and 0 <= response < len(options)
    elif question["format"] == "msq":
        valid = (isinstance(response, list) and bool(response) and len(response) == len(set(response))
                 and all(0 <= choice < len(options) for choice in response))
    else:
        valid = grading.is_numeric_response(str(response).strip())
    if not valid:
        raise HTTPException(422, "response does not match the question format")


def _form(release, goal, seed):
    return gre.form(seed, release.supply) if goal == gre.GOAL else release.form(goal, seed)


def _validate_framing(case, step, response):
    if response is None:
        return
    notes = {note["id"] for note in case["notes"]}
    if step == "tags":
        valid = isinstance(response, dict) and response.keys() <= notes and all(
            isinstance(tag, str) and tag in case["tag_options"] for tag in response.values()
        )
    elif step == "segment":
        valid = isinstance(response, str) and response in case["segment_options"]
    else:
        valid = (
            isinstance(response, dict) and response.keys() == {"user", "need", "note_ids"}
            and isinstance(response["user"], str) and response["user"] in case["segment_options"]
            and isinstance(response["need"], str) and response["need"] in case["need_options"]
            and isinstance(response["note_ids"], list) and set(response["note_ids"]) <= notes
        )
    if not valid:
        raise HTTPException(422, "response does not match the framing step")


def _state(form, attempt, *, release, now, section=None, section_deadline=None, deadline=None):
    public = {**_summary(form), "bank_release": release.version, "status": "ready"}
    if attempt is None:
        return public
    if deadline is None:
        deadline = attempt["started_at"] + form["time_limit_s"]
    public.update(attempt_id=str(attempt["attempt_id"]), started_at=attempt["started_at"], deadline_at=deadline,
                  responses=attempt["responses"], remaining_s=max(0, deadline - now))
    if attempt["result"] is not None:
        result = dict(attempt["result"])
        if reviews := wrong_reviews(result["results"]):
            result["wrong_items"] = reviews
        return {**public, "status": "complete", "remaining_s": 0, "reason": attempt["reason"],
                "result": result}
    if section is not None:
        public.update(section=section, section_deadline_at=section_deadline,
                      remaining_s=max(0, section_deadline - now))
    return {**public, "status": "in_progress", "questions": [
        {**({} if section_spec["modality"] in ("framing", canvas_grading.MODALITY) else release.question(spec["id"])),
         **spec, "section": section_spec["name"]}
        for index, section_spec in enumerate(form["sections"]) if section is None or section == index
        for spec in section_spec["items"]]}


def _operate(sid, goal, *, start=False, ref=None, answer=None, submit=False, canvas=False, advance=False):
    late = False
    graded_now = None
    with _student(sid), db.connect(autocommit=False) as conn:
        seed_goal = _seed_goal(goal)
        if advance and seed_goal != gre.GOAL:
            raise HTTPException(404, "this mock has no section advance")
        release = mock_bank.active_bank()
        if seed_goal == "goal_quant":
            if ref is not None:
                raise HTTPException(409, "use the Quant round's action endpoint")
            return RedirectResponse(f"/api/students/{sid}/mock/quant/1", status_code=307)
        seed = 0
        form = _form(release, seed_goal, seed)
        identity = release.fingerprint(form)
        now = _now()
        params = (sid, seed_goal)
        if form["status"] != "full":
            if start or ref is not None:
                raise HTTPException(409, _summary(form))
            return {**_summary(form), "bank_release": release.version}
        if start:
            conn.execute("""INSERT INTO p1_goal_mock (student_id, goal, attempt_id, started_at, fingerprint)
                            VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""", (*params, uuid4(), now, identity))
        attempt = conn.execute("""SELECT attempt_id, started_at, fingerprint, responses, result, reason, first_section_ended_at
                                  FROM p1_goal_mock WHERE student_id = %s AND goal = %s FOR UPDATE""",
                               params).fetchone()
        if ref is not None and (attempt is None or attempt["attempt_id"] != ref.attempt_id):
            raise HTTPException(409, "reload the current mock attempt")
        if attempt is None:
            return _state(form, None, release=release, now=now)
        if attempt["fingerprint"] != identity:
            raise HTTPException(409, "the bank or mock policy changed after this attempt started")
        now = _now()
        deadline = attempt["started_at"] + form["time_limit_s"]
        section = section_deadline = None
        if seed_goal == gre.GOAL:
            first_end = attempt["started_at"] + form["sections"][0]["time_limit_s"]
            if advance and attempt["result"] is None and attempt["first_section_ended_at"] is None and now < first_end:
                conn.execute("UPDATE p1_goal_mock SET first_section_ended_at = %s WHERE student_id = %s AND goal = %s",
                             (now, *params))
                attempt["first_section_ended_at"] = now
            if attempt["first_section_ended_at"] is not None:
                first_end = attempt["first_section_ended_at"]
                deadline = first_end + form["sections"][1]["time_limit_s"]
            section = int(now >= first_end)
            section_deadline = deadline if section else first_end
            if section:
                form = gre.adaptive_form(form, release.supply, attempt["responses"])
        if attempt["result"] is None and (submit or now >= deadline):
            result = (gre.grade(form, release.supply, attempt["responses"])
                      if seed_goal == gre.GOAL else release.grade(seed_goal, seed, attempt["responses"]))
            reason = "time_limit" if now >= deadline else "submitted"
            conn.execute("UPDATE p1_goal_mock SET result = %s, reason = %s WHERE student_id = %s AND goal = %s",
                         (Jsonb(result), reason, *params))
            attempt.update(result=result, reason=reason)
            graded_now = result
        if answer is not None:
            qid, value = answer
            late = attempt["result"] is not None
            if not late:
                visible = form["sections"] if section is None else [form["sections"][section]]
                match = next(((part, spec) for part in visible for spec in part["items"]
                              if spec["id"] == qid), None)
                if match is None:
                    raise HTTPException(422, "question does not belong to this attempt")
                part, spec = match
                if canvas != (part["modality"] == canvas_grading.MODALITY):
                    raise HTTPException(422, "use the answer endpoint for this task")
                if canvas:
                    value = canvas_grading.storable_document(value)
                elif part["modality"] == "framing":
                    _validate_framing(part["case"], spec["format"], value)
                else:
                    _validate(release.question(qid), value)
                attempt["responses"][qid] = value
                conn.execute("UPDATE p1_goal_mock SET responses = %s WHERE student_id = %s AND goal = %s",
                             (Jsonb(attempt["responses"]), *params))
        state = _state(form, attempt, release=release, now=now, section=section,
                       section_deadline=section_deadline, deadline=deadline)
    if graded_now is not None:  # after the transaction: the answers go to the core loop as timed evidence
        mock_bank.bridge_results(sid, "goal_mock", f"{seed_goal}:{attempt['attempt_id']}", graded_now.get("results") or {})
    if late:
        raise HTTPException(409, "this mock attempt is complete")
    return state


@router.get("/{goal}/attempt", description="For GRE_QUANT, returns only the current server-timed section.")
def attempt_state(sid: str, goal: str):
    return _operate(sid, goal)


@router.post("/{goal}/attempt", description="Starts or resumes a goal mock, including GRE_QUANT.")
def start_attempt(sid: str, goal: str):
    return _operate(sid, goal, start=True)


@router.put("/{goal}/attempt/answers/{qid}")
def save_answer(sid: str, goal: str, qid: str, body: Answer):
    return _operate(sid, goal, ref=body, answer=(qid, body.response))


@router.post("/{goal}/attempt/submit")
def submit_attempt(sid: str, goal: str, body: AttemptRef):
    return _operate(sid, goal, ref=body, submit=True)


@router.post("/{goal}/attempt/advance")
def advance_section(sid: str, goal: str, body: AttemptRef):
    """Finish GRE Quant section 1 early, starting the section 2 clock once."""
    return _operate(sid, goal, ref=body, advance=True)


@canvas_routes.put("/{goal}/attempt/canvas/{qid}")
def save_canvas_answer(sid: str, goal: str, qid: str, body: CanvasAnswer):
    return _operate(sid, goal, ref=body, answer=(qid, body.response), canvas=True)


if canvas_grading.enabled():
    router.include_router(canvas_routes)
