"""D8a: show_cards reads the student's engine progress and goal tally."""
from __future__ import annotations

import json
import sys
import threading
from collections import Counter

import pytest

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent
from prototype import api
from prototype.api import context, engine, flags, views
from prototype.api.plux import agent_context, lanes, tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger

SID = "d8a-student"


@pytest.fixture()
def seeded(monkeypatch):
    # Use the engine's own seed, evidence store and proof rules. Only the API
    # services backed by Postgres and the catalogue lookup are replaced.
    seed, students = mock_seed()
    student = {**students[0], "student_id": SID}
    monkeypatch.setattr(settings, "ACTIVE", settings.PRESETS["d017"].copy())
    world = engine.World.__new__(engine.World)
    world.lock = threading.RLock()
    world.kg = KnowledgeGraph(seed)
    world.store = Store(world.kg, Calibration())
    world.store.reset_all([student])
    monkeypatch.setattr(engine, "_world", world)
    monkeypatch.setattr(flags, "held_questions", lambda sid: set())
    monkeypatch.setattr(tools.kgdata, "known", world.kg.micro.__contains__)
    goal = world.kg.goals[world.profile(SID).goal_id]
    proven, practising, untouched = list(goal.targets)[:3]

    def record(topic, day, item, signal="diagnostic_quiz"):
        _, _, state = world.store.append_event(EvidenceEvent(
            event_id=0, student_id=SID, node_id=topic, item_id=item, signal_type=signal,
            timestamp_days=day, raw_score=100, time_spent_mins=10,
        ))
        return state

    for i in range(40):
        proof = record(proven, 2, f"d8a-proof-{i}")
        if proof.proficiency_demonstrated:
            break
    assert proof.proficiency_demonstrated and proof.next_review_day is not None
    record(practising, 1, "d8a-practice")
    completion = record(practising, 3, "d8a-lesson", "module_completion")
    assert completion.last_timestamp_days == 3
    due_day = proof.next_review_day
    monkeypatch.setattr(world, "clock", lambda sid: due_day)
    yield world, [proven, practising, untouched]
    world.store.db.close()


def _ctx():
    return tools.Ctx(student_id=SID, lane="main", untrusted=False, page={}, memories=[])


def test_show_cards_does_not_start_the_engine(monkeypatch):
    monkeypatch.setattr(engine, "_world", None)
    assert tools.run("show_cards", {}, _ctx()) == {"shown": []}
    assert engine.current_world() is None


def test_show_cards_without_importing_the_engine(monkeypatch):
    monkeypatch.delattr(api, "engine")
    monkeypatch.setitem(sys.modules, engine.__name__, None)
    assert tools.run("show_cards", {}, _ctx()) == {"shown": []}


def test_tally_matches_readiness(seeded):
    world, _ = seeded
    readiness = views.readiness(world, SID)
    out = tools.run("show_cards", {}, _ctx())
    goal = world.kg.goals[world.profile(SID).goal_id]
    assert out["shown"] == [card["id"] for card in out["cards"]] == list(goal.targets)
    counts = Counter(card["state"] for card in out["cards"])
    assert out["tally"] == {
        "goal": goal.name, "total": readiness["topics"], "proven": readiness["proven"],
        "practising": readiness["practising"] - readiness["proven"],
        "not_started": readiness["topics"] - readiness["practising"],
    }
    assert all(counts[state] == out["tally"][state] > 0 for state in ("proven", "practising", "not_started"))


def test_card_states_and_dates_match_the_engine(seeded):
    world, ids = seeded
    proven, practising, untouched = ids
    states, now = world.states(SID), world.clock(SID)
    assert views.proof_state(states[proven], True, False, now) == "review_due"
    assert views.proof_state(states[practising], True, False, now) == "practising"
    assert views.proof_state(states[untouched], False, False, now) == "not_started"

    out = tools.run("show_cards", {"ids": ids}, _ctx())
    assert out == {"shown": ids, "cards": [
        {"id": proven, "state": "proven", "last_check_day": 2,
         "next_check_day": views.progress(states[proven])["next_review_day"], "check_due": True},
        {"id": practising, "state": "practising", "last_check_day": 1,
         "next_check_day": None, "check_due": False},
        {"id": untouched, "state": "not_started", "last_check_day": None,
         "next_check_day": None, "check_due": False},
    ]}


def test_map_returns_progress_without_goal_tally(seeded):
    _, (card_id, *_) = seeded
    ctx = _ctx()
    out = tools.run("show_cards", {"around": {"skill": card_id, "steps": 1}}, ctx)
    assert "tally" not in out
    assert out["shown"] == [card["id"] for card in out["cards"]] == tools.kgdata.around(card_id, 1)
    assert ctx.shows == [{"kind": "map", "data": {"ids": out["shown"]}}]


def test_nothing_is_written(seeded):
    world, _ = seeded

    def snapshot():
        return (world.store.db.total_changes, world.store.events(SID), world.store.states(SID),
                world.profile(SID), world.store.latest_plan(SID), world.clock(SID))

    before = snapshot()
    ctx = _ctx()
    tools.run("show_cards", {}, ctx)
    assert ctx.staged == [] and ctx.rehearsed == []
    assert snapshot() == before


def test_agent_offers_show_cards_and_passes_progress_to_the_model(seeded, monkeypatch):
    world, _ = seeded
    proven = views.readiness(world, SID)["proven"]
    reply = f"You have proven {proven} topics."

    class Script:
        def next(self, offered, messages):
            assert "show_cards" in offered
            if messages[-1]["role"] != "tool":
                return {"tool": "show_cards", "args": {"ids": None, "around": None}}
            assert json.loads(messages[-1]["content"])["tally"]["proven"] == proven
            return {"text": reply}

    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    monkeypatch.setattr(agent_context, "gather", lambda *args, **kwargs: context.Inputs())
    out = run_turn(TurnIn(student_id=SID, text="How am I doing?"), model=Script(), ledger=MemoryLedger())
    assert out.sentences == [reply] and not out.writes
    description = next(t["function"]["description"] for t in tools.TOOLS if t["function"]["name"] == "show_cards")
    assert "how am I doing" in description and "tally" in description
