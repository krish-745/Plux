"""Run the reported Quant online test against the checked item and M20 banks."""

from __future__ import annotations

import json
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from functools import cache, cached_property
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from bank.games.market_making.engine import Game
from prototype.api import db, mock_bank
from prototype.api.config import ROOT
from prototype.api.engine import world
from prototype.api.plux import lanes, roleplay
from prototype.api.teaching_sources import wrong_reviews

router = APIRouter(prefix="/api/students/{sid}/mock/quant", tags=["quant mock"])
interview_router = APIRouter(prefix="/api/students/{sid}/mock/quant-interview", tags=["quant interview"])
arena_router = APIRouter(prefix="/api/students/{sid}/arena/mental-maths", tags=["arena"])
FormId = Literal["1", "2", "3"]
SPRINT_ID = "21"  # Independent persistence slot in p1_quant_mock.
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
    release: mock_bank.ActiveBank
    built: dict

    @cached_property
    def objective(self) -> tuple[dict, ...]:
        return tuple(item for section in self.sections if section["modality"] == "objective"
                     for item in section["items"])

    @cached_property
    def fingerprint(self) -> str:
        # Bump the rules version when an adapter or M20 engine change alters playback or scoring.
        return self.release.fingerprint([2, self.built, self.scenario])


@cache
def _scenarios() -> dict[str, dict]:
    path = BANK / "games" / "market_making" / "scenarios.json"
    return {scenario["description"]: scenario for scenario in json.loads(path.read_text(encoding="utf-8"))}


def _form(form_id: str) -> Form:
    release = mock_bank.active_bank()
    if form_id == SPRINT_ID:
        raw = release.form("goal_quant", 0)
        sprint = raw["sections"][0]
        short = [slot for slot in raw["short_slots"] if slot["section"] == sprint["name"]]
        built = {**raw, "sections": [sprint], "short_slots": short,
                 "status": "short_slots" if short else "full"}
        return Form(sprint["name"], "reported format", (sprint,), {}, release, built)
    raw = release.form("goal_quant", int(form_id) - 1)
    sections = tuple(raw["sections"])
    scenario = _scenarios().get(sections[-1].get("scenario_ref"), {})
    return Form(f"Quant Online Test Form {form_id}", "reported format", sections, scenario, release, raw)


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


@interview_router.post("")
def start_interview(sid: str) -> dict:
    """Offer a seeded probability interview for the Plux role-play turn API."""
    with _student(sid):
        if not lanes.phase_l():
            raise HTTPException(503, "probability interviews require PLUX_LANES_L")
        brief = roleplay.pick_brief(sid, "M5")
        if brief is None:
            raise HTTPException(503, "no published probability interview briefs")
        session = roleplay.STORE.create(sid, "M5", brief, None)
        return {**session.public(), "time_limit_s": roleplay.MAX_SECONDS,
                "evidence_status": "Practised", "turn_url": "/api/plux/turn",
                "page": {"modality_session": session.id, "kind": session.kind}}


def _section_summary(section: dict, scenario: dict) -> dict:
    summary = {"name": section["name"], "modality": section.get("modality"),
               "questions": len(section["items"]), "time_limit_s": section.get("time_limit_s")}
    if section.get("modality") == "market_game":
        summary.update(modality="M20", turns=scenario.get("turns", 0))
    if section.get("navigation"):
        summary["navigation"] = section["navigation"]
    return summary


def _current_round(form: Form, attempt: dict, now: float):
    actions = {action["step"]: action["at"] for action in attempt["actions"]}
    entered = attempt["started_at"]
    start = 0
    for index, section in enumerate(form.sections):
        count = form.scenario["turns"] if section["modality"] == "market_game" else len(section["items"])
        deadline = entered + section["time_limit_s"]
        missing = next((step for step in range(start, start + count) if step not in actions), None)
        if missing is not None and now < deadline:
            return missing, index, deadline
        entered = deadline if missing is not None else actions[start + count - 1]
        start += count
    return start, None, entered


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


def _grade(form: Form, actions: list[dict], *, full_market: bool):
    answers = {form.objective[entry["step"]]["id"]: entry["response"]
               for entry in actions if entry["type"] == "answer"}
    quotes = [(entry["bid"], entry["ask"], entry["size"]) for entry in actions if entry["type"] == "quote"]
    return form.release.grade("goal_quant", form.built["seed"], answers,
                              market_quotes=quotes if full_market else None)


def _objective_score(form: Form, results: dict) -> list[dict]:
    result = []
    for section in form.sections:
        if section["modality"] != "objective":
            continue
        points, right, wrong, skipped = Fraction(), 0, 0, 0
        for spec in section["items"]:
            correct = results[spec["id"]]
            if correct is None:
                skipped += 1
            elif correct:
                points += spec["marks"]
                right += 1
            else:
                points -= Fraction(spec["negative"])
                wrong += 1
        result.append({"name": section["name"], "points": int(points) if points.denominator == 1 else str(points),
                       "right": right, "wrong": wrong,
                       "skipped": skipped, "max_points": sum(item["marks"] for item in section["items"])})
    return result


def _game(form: Form, actions: list[dict]) -> tuple[Game, list[dict]]:
    game = Game(form.scenario)
    fills = []
    for entry in actions:
        if entry["type"] == "quote":
            fills = game.quote(entry["bid"], entry["ask"], entry["size"])
    return game, fills


def _state(form: Form, attempt: dict | None, now: float, sid: str | None = None) -> dict:
    public = {"name": form.name, "label": form.label,
              "sections": [_section_summary(section, form.scenario) for section in form.sections]}
    if form.built["status"] != "full":
        return {**public, "status": form.built["status"], "short_slots": form.built["short_slots"]}
    if attempt is None:
        return {**public, "status": "ready"}

    _check_form(form, attempt)
    step, section_index, deadline = _current_round(form, attempt, now)
    if section_index is not None and form.sections[section_index]["modality"] == "objective":
        item = form.release.question(form.objective[step]["id"])
        text = "\n\n".join(part for part in (item["stem"], item["text"]) if part)
        return {**public, "status": "question", "step": step, "section": section_index,
                "position": step - sum(len(s["items"]) for s in form.sections[:section_index]) + 1,
                "remaining_s": max(0, deadline - now),
                "question": {"format": item["format"], "text": text, "options": item["options"]}}
    if section_index is None:
        quotes = sum(action["type"] == "quote" for action in attempt["actions"])
        grade = _grade(form, attempt["actions"], full_market=quotes == form.scenario.get("turns"))
        result = {**public, "status": "complete", "objective_scores": _objective_score(form, grade["results"]),
                  "market_score": grade["market_metrics"]}
        if reviews := wrong_reviews(grade["results"]):
            result["wrong_items"] = reviews
        if sid is not None:  # the finished attempt's answers go to the core loop (idempotent per attempt and question)
            mock_bank.bridge_results(sid, "quant_mock", f"quant{form.built['seed']}:{attempt['started_at']}", grade["results"])
        return result
    game, fills = _game(form, attempt["actions"])
    return {**public, "status": "market", "step": step, "section": len(form.sections) - 1,
            "market": {"turn": game.turn + 1, "turns": form.scenario["turns"],
                       "inventory": game.inventory, "inventory_limit": form.scenario["limit"],
                       "tick_size": form.scenario["tick_size"], "last_fills": fills, "example_quote": EXAMPLE_QUOTE}}


def _check_form(form: Form, attempt: dict) -> None:
    if attempt["form_fingerprint"] != form.fingerprint:
        raise HTTPException(409, "this Quant mock changed after the attempt started")


def _validate_action(form: Form, action: Step) -> dict:
    objective = form.objective
    if action.step < len(objective) and isinstance(action, Answer):
        item_id = objective[action.step]["id"]
        value = _answer_value(form.release.question(item_id), action.response)
        if isinstance(value, Fraction):
            key = form.release.supply.items[item_id].key
            value = str(value) if key.rational is not None else str(Decimal(value.numerator) / Decimal(value.denominator))
        return {"response": value}
    if len(objective) <= action.step < len(objective) + form.scenario.get("turns", 0) and isinstance(action, Quote):
        if action.bid >= action.ask:
            raise ValueError("the bid must be below the ask")
        return {}
    raise ValueError("this step does not accept that action")


@router.get("")
def form_list(sid: str) -> list[dict]:
    """List the available reported-format forms."""
    with _student(sid):
        return [{"id": form_id, **_state(_form(form_id), None, 0)} for form_id in ("1", "2", "3")]


@router.get("/{form_id}")
def get_attempt(sid: str, form_id: FormId) -> dict:
    """Read an attempt without starting the sprint or advancing its saved progress."""
    with _student(sid), db.cursor() as cur:
        form = _form(form_id)
        cur.execute("SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s",
                    (sid, int(form_id)))
        attempt = cur.fetchone()
    return _state(form, attempt, _now(), sid)


@router.post("/{form_id}")
def start_attempt(sid: str, form_id: FormId) -> dict:
    """Start once. Repeating the request resumes the same attempt and clock."""
    with _student(sid), db.connect(autocommit=False) as conn:
        form = _form(form_id)
        if form.built["status"] != "full":
            raise HTTPException(409, _state(form, None, 0))
        conn.execute(
            "INSERT INTO p1_quant_mock (student_id, form_id, started_at, form_fingerprint) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
            (sid, int(form_id), _now(), form.fingerprint),
        )
        attempt = conn.execute(
            "SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s",
            (sid, int(form_id)),
        ).fetchone()
    return _state(form, attempt, _now(), sid)


@router.post("/{form_id}/action")
def submit(sid: str, form_id: FormId, action: Step) -> dict:
    """Accept one answer, skip or quote for the current step. Identical retries return the saved state."""
    params = (sid, int(form_id))
    entry = action.model_dump()
    # Serialise concurrent requests for this attempt. A failed validation rolls back without advancing.
    with _student(sid), db.connect(autocommit=False) as conn:
        form = _form(form_id)
        if form.built["status"] != "full":
            raise HTTPException(409, _state(form, None, 0))
        attempt = conn.execute(
            "SELECT started_at, form_fingerprint, actions FROM p1_quant_mock WHERE student_id = %s AND form_id = %s FOR UPDATE", params,
        ).fetchone()
        if attempt is None:
            raise HTTPException(409, "start the Quant mock first")
        _check_form(form, attempt)
        now = _now()
        try:
            entry.update(_validate_action(form, action))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if any({k: v for k, v in old.items() if k != "at"} == entry for old in attempt["actions"]):
            return _state(form, attempt, now, sid)
        step, section_index, _ = _current_round(form, attempt, now)
        if action.step != step or section_index is None:
            raise HTTPException(409, "the Quant mock moved on; reload to get the current step")
        attempt["actions"].append({**entry, "at": now})
        conn.execute("UPDATE p1_quant_mock SET actions = %s WHERE student_id = %s AND form_id = %s",
                     (Jsonb(attempt["actions"]), *params))
        return _state(form, attempt, now, sid)


@arena_router.get("")
def sprint_state(sid: str) -> dict:
    """Read the standalone M21 pool or its current attempt without starting the 8-minute clock."""
    return get_attempt(sid, SPRINT_ID)


@arena_router.post("")
def start_sprint(sid: str) -> dict:
    """Start or resume the server-timed, forward-only 80-question Arena sprint."""
    return start_attempt(sid, SPRINT_ID)


@arena_router.post("/action")
def sprint_answer(sid: str, action: Answer) -> dict:
    """Answer or skip the current question. Right +1, wrong -1, skipped 0."""
    return submit(sid, SPRINT_ID, action)
