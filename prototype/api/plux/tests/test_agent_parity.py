"""Professor parity checks for practice doubts, /btw and role-play on the agent route."""
from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api import professor, retrieval_port
from prototype.api.plux import agent, agent_context, lanes, modality, roleplay, router
from prototype.api.plux.ledger import MemoryLedger


class Script:
    def __init__(self, *steps):
        self.steps = list(steps)
        self.offered = []

    def next(self, offered, messages=None):
        self.offered.append(sorted(offered))
        return self.steps.pop(0) if self.steps else {"text": "A short answer from the notes. [n_stack]"}


def _events(response):
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("LLM_STORE", "sqlite")
    monkeypatch.setattr(agent_context, "gather", lambda *args: (_ for _ in ()).throw(RuntimeError("no records")))
    app = FastAPI()
    app.include_router(router.router)
    return app


def _post(client, monkeypatch, script, payload):
    monkeypatch.setattr(router, "run_turn", lambda inp: agent.run_turn(
        inp, model=script, ledger=MemoryLedger(), sleep=lambda _seconds: None,
    ))
    return _events(TestClient(client).post("/api/plux/turn", json=payload))


def test_practice_doubt_is_an_aside_and_blocks_the_open_answer(client, monkeypatch):
    monkeypatch.setattr(professor, "leak", lambda text, item: ["answer leak"] if "secret answer" in text else [])
    events = _post(client, monkeypatch, Script({"text": "The secret answer is B."}), {
        "student_id": "S900", "text": "Why is this option useful?",
        "page": {"screen": "practise", "item_id": "q-open"},
    })
    assert events[-1]["type"] == "done" and events[-1]["lane"] == "side"
    assert any(event["type"] == "resume" for event in events)
    assert all("secret answer" not in event.get("delta", "").lower() for event in events)


def test_btw_answers_from_notes_and_returns_to_the_main_thread(client, monkeypatch):
    monkeypatch.setattr(retrieval_port, "passages", lambda profile, query, k, qvec=None, off_record=False: [{
        "id": "n_stack", "title": "Stack notes", "text": "A stack is last in, first out.",
        "sources": [],
    }])
    script = Script(
        {"tool": "search_notes", "args": {"query": "what is a stack", "card": None}},
        {"text": "A stack is last in, first out. [n_stack]"},
    )
    events = _post(client, monkeypatch, script, {
        "student_id": "S900", "text": "/btw what is a stack?", "page": {"screen": "today"},
    })
    assert events[-1]["type"] == "done" and events[-1]["lane"] == "side"
    assert any(event["type"] == "tool" and event["name"] == "search_notes" for event in events)
    assert any(event["type"] == "resume" for event in events)
    assert events[-1]["cites"] == ["n_stack"]


def test_roleplay_uses_main_route_with_no_write_tool_and_ends_on_end(client, monkeypatch):
    clock = type("Clock", (), {"__call__": lambda self: 1000.0})()
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store(clock=clock))
    session = modality.start("S900", "GOAL_QUANT", "M5", None, "")["session_id"]
    page = {"modality_session": session, "kind": "M5"}
    script = Script({"text": "Tell me about your approach."})
    first = _post(client, monkeypatch, script, {"student_id": "S900", "text": "ready", "page": page})
    assert first[-1]["type"] == "done" and first[-1]["lane"] == "main"
    assert any(event["type"] == "roleplay" and event["status"] == "live" for event in first)
    assert script.offered == [["end_roleplay"]]
    ended = _post(client, monkeypatch, Script(), {
        "student_id": "S900", "text": "", "page": page, "end": True,
    })
    assert ended[-1]["type"] == "done" and ended[-1]["lane"] == "main"
    assert any(event["type"] == "roleplay" and event["end_reason"] == "student" for event in ended)
