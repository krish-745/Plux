"""Run the reported Quant online test against the checked item and M20 banks."""

from __future__ import annotations

import hashlib
import json
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
from functools import cache, cached_property
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from bank.games.market_making.engine import Game
from prototype.api import db, grading
from prototype.api.config import ROOT
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/mock/quant", tags=["quant mock"])
FormId = Literal["1", "2", "3"]
BANK = ROOT / "bank"
# Public example from the two-sided quote note. The quote is independent of the private scenario.
EXAMPLE_QUOTE = {"bid": 98, "ask": 102, "size": 1}
NUMBER = re.compile(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


@dataclass(frozen=True)
class Form:
    name: str
    label: str
    sections: tuple[dict, ...]
    scenario: dict

    @cached_property
    def objective(self) -> tuple[dict, ...]:
        return tuple(item for section in self.sections[:-1] for item in section["items"])

    @cached_property
    def fingerprint(self) -> str:
        # Bump the rules version when an adapter or M20 engine change alters playback or scoring.
        content = [1, self.name, self.label, self.sections, self.scenario,
                   [_items()[item["id"]] for item in self.objective]]
        return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@cache
def _items() -> dict:
    rows = {}
    for family in ("mental_maths_sprint", "probability", "sequences"):
        for line in (BANK / "out" / f"{family}.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            rows[row["id"]] = row
    return rows


@cache
def _scenarios() -> dict[str, dict]:
    path = BANK / "games" / "market_making" / "scenarios.json"
    return {scenario["description"]: scenario for scenario in json.loads(path.read_text(encoding="utf-8"))}


@cache
def _form(form_id: FormId) -> Form:
    raw = json.loads((BANK / "mocks" / "out" / f"quant_form_{form_id}.json").read_text(encoding="utf-8"))
    sections = tuple(raw["sections"])
    return Form(raw["name"], raw["label"], sections, _scenarios()[sections[-1]["scenario_ref"]])


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    step: Annotated[StrictInt, Field(ge=0)]


class Answer(Action):
    type: Literal["answer"]
    response: StrictInt | Annotated[str, StringConstraints(max_length=80)] | None


Price = Annotated[StrictInt, Field(ge=-1_000_000, le=1_000_000)]


class Quote(Action):
    type: Literal["quote"]
    bid: Price
    ask: Price
    size: Annotated[StrictInt, Field(gt=0, le=1_000_000)]


Step = Annotated[Answer | Quote, Field(discriminator="type")]


def _now() -> float:
    return time.time()


@contextmanager
def _student(sid: str):
    w = world()
    # Reset removes some students and clears their attempts under this same lock.
    with w.lock:
        if sid not in w.student_ids:
            raise HTTPException(404, f"unknown student {sid}")
        yield


def _section_summary(section: dict, scenario: dict) -> dict:
    summary = {"name": section["name"], "modality": section.get("modality"),
               "questions": len(section["items"]), "time_limit_s": section.get("time_limit_s")}
    if section.get("modality") == "M20":
        summary["turns"] = scenario["turns"]
    return summary


def _current_step(form: Form, attempt: dict, now: float) -> int:
    actions = attempt["actions"]
    step = actions[-1]["step"] + 1 if actions else 0
    sprint = form.sections[0]
    if now >= attempt["started_at"] + sprint["time_limit_s"]:
        return max(step, len(sprint["items"]))
    return step


def _answer_value(item: dict, response: int | str | None) -> int | Fraction | None:
    if response is None:
        return None
    if item["format"] == "mcq":
        if isinstance(response, int) and 0 <= response < len(item["options"]):
            return response
        raise ValueError("choose an option by its zero-based index")
    if isinstance(response, int):
        return Fraction(response)
    raw = response.strip().replace("−", "-")
    if NUMBER.fullmatch(raw):
        try:
            return Fraction(raw)
        except ZeroDivisionError:
            pass
    raise ValueError("enter a number as an integer, decimal or fraction")


def _objective_score(form: Form, actions: list[dict]) -> list[dict]:
    answers = {entry["step"]: entry["response"] for entry in actions if entry["type"] == "answer"}
    result = []
    step = 0
    for section in form.sections[:-1]:
        points = right = wrong = skipped = 0
        for spec in section["items"]:
            item = _items()[spec["id"]]
            answer = _answer_value(item, answers.get(step))
            step += 1
            if answer is None:
                skipped += 1
                continue
            if item["format"] == "mcq":
                key = grading.parse_key("mcq", item["answer"], item["options"])
                correct = grading.grade(key, answer)
            else:
                correct = answer == Fraction(item["answer"])
            if correct:
                points += spec["marks"]
                right += 1
            else:
                points -= spec["negative"]
                wrong += 1
        result.append({"name": section["name"], "points": points, "right": right, "wrong": wrong,
                       "skipped": skipped, "max_points": sum(item["marks"] for item in section["items"])})
    return result


def _game(form: Form, actions: list[dict]) -> tuple[Game, list[dict]]:
    game = Game(form.scenario)
    fills = []
    for entry in actions:
        if entry["type"] == "quote":
            fills = game.quote(entry["bid"], entry["ask"], entry["size"])
    return game, fills


def _state(form: Form, attempt: dict | None, now: float) -> dict:
    public = {"name": form.name, "label": form.label,
              "sections": [_section_summary(section, form.scenario) for section in form.sections]}
    if attempt is None:
        return {**public, "status": "ready"}

    _check_form(form, attempt)
    step = _current_step(form, attempt, now)
    section_start = 0
    for section_index, section in enumerate(form.sections[:-1]):
        section_size = len(section["items"])
        if step < section_start + section_size:
            index = step - section_start
            item = _items()[section["items"][index]["id"]]
            return {
                **public, "status": "question", "step": step, "section": section_index,
                "position": index + 1,
                "remaining_s": max(0, attempt["started_at"] + section["time_limit_s"] - now)
                if "time_limit_s" in section else None,
                "question": {"format": item["format"],
                             "text": item["question_text"], "options": item.get("options")},
            }
        section_start += section_size

    game, fills = _game(form, attempt["actions"])
    if game.turn == form.scenario["turns"]:
        return {**public, "status": "complete", "objective_scores": _objective_score(form, attempt["actions"]),
                "market_score": game.scores()}
    return {**public, "status": "market", "step": step, "section": len(form.sections) - 1,
            "market": {"turn": game.turn + 1, "turns": form.scenario["turns"],
                       "inventory": game.inventory, "inventory_limit": form.scenario["limit"],
                       "tick_size": form.scenario["tick_size"], "last_fills": fills, "example_quote": EXAMPLE_QUOTE}}


def _check_form(form: Form, attempt: dict) -> None:
    if attempt["form_fingerprint"] != form.fingerprint:
        raise HTTPException(409, "this Quant mock changed after the attempt started")


def _validate_action(form: Form, action: Step) -> None:
    objective = form.objective
    if action.step < len(objective) and isinstance(action, Answer):
        _answer_value(_items()[objective[action.step]["id"]], action.response)
        return
    if len(objective) <= action.step < len(objective) + form.scenario["turns"] and isinstance(action, Quote):
        if action.bid >= action.ask:
            raise ValueError("the bid must be below the ask")
        return
    raise ValueError("this step does not accept that action")


@router.get("")
def form_list(sid: str) -> list[dict]:
    """List the available reported-format forms."""
    with _student(sid):
        return [{"id": form_id, **_state(_form(form_id), None, 0)} for form_id in ("1", "2", "3")]


@router.get("/{form_id}")
def get_attempt(sid: str, form_id: FormId) -> dict:
    """Read an attempt without starting the sprint or advancing its saved progress."""
    form = _form(form_id)
    with _student(sid), db.cursor() as cur:
        cur.execute("SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s",
                    (sid, int(form_id)))
        attempt = cur.fetchone()
    return _state(form, attempt, _now())


@router.post("/{form_id}")
def start_attempt(sid: str, form_id: FormId) -> dict:
    """Start once. Repeating the request resumes the same attempt and clock."""
    form = _form(form_id)
    with _student(sid), db.connect(autocommit=False) as conn:
        conn.execute(
            "INSERT INTO p1_quant_mock (student_id, form_id, started_at, form_fingerprint) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
            (sid, int(form_id), _now(), form.fingerprint),
        )
        attempt = conn.execute(
            "SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s",
            (sid, int(form_id)),
        ).fetchone()
    return _state(form, attempt, _now())


@router.post("/{form_id}/action")
def submit(sid: str, form_id: FormId, action: Step) -> dict:
    """Accept one answer, skip or quote for the current step. Identical retries return the saved state."""
    form = _form(form_id)
    params = (sid, int(form_id))
    entry = action.model_dump()
    # Serialise concurrent requests for this attempt. A failed validation rolls back without advancing.
    with _student(sid), db.connect(autocommit=False) as conn:
        attempt = conn.execute(
            "SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s FOR UPDATE", params,
        ).fetchone()
        if attempt is None:
            raise HTTPException(409, "start the Quant mock first")
        _check_form(form, attempt)
        now = _now()
        if entry in attempt["actions"]:
            return _state(form, attempt, now)
        if action.step != _current_step(form, attempt, now):
            raise HTTPException(409, "the Quant mock moved on; reload to get the current step")
        try:
            _validate_action(form, action)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        attempt["actions"].append(entry)
        conn.execute("UPDATE p1_quant_mock SET actions = %s WHERE student_id = %s AND form_id = %s",
                     (Jsonb(attempt["actions"]), *params))
        return _state(form, attempt, now)
