"""DEMO-BOARD: the one-page Board demo. Off by default; on, a turn runs the real agent loop, ground() and the Board
runtime, and returns {reply, tools, steps, scene, sources}. Grading stays on the server."""
from __future__ import annotations

import json
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class Script:
    """Plays back agent steps, then a closing line."""

    def __init__(self, *steps):
        self.steps = list(steps)

    def next(self, offered, messages=None):
        return self.steps.pop(0) if self.steps else {"text": "Here is how a search tree places a new key."}


def test_demo_routes_are_off_by_default(monkeypatch):
    from prototype.api import demo_board
    from prototype.api.main import app

    monkeypatch.delenv("FUNDA_DEMO_BOARD", raising=False)
    assert not demo_board.enabled()
    assert not any(p.startswith("/demo") for p in app.openapi()["paths"])
    assert TestClient(app).get("/demo/board").status_code == 404


@pytest.fixture
def demo(client, monkeypatch):
    from prototype.api.demo_board import mount_demo

    monkeypatch.setenv("LLM_FAKE", "1")
    app = FastAPI()
    mount_demo(app)
    return TestClient(app)


def test_page_is_one_file_with_no_network_loads(demo):
    r = demo.get("/demo/board")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    html = r.text
    assert "<script>" in html and "/demo/board/turn" in html
    # nothing fetched from anywhere else: no external src, href, @import or url()
    assert not re.search(r"""(?:src|href)\s*=\s*["']?https?://|@import|url\(\s*["']?https?://""", html)
    assert demo.get("/demo/board/config").json()["student_id"] == "S028"


def test_turn_runs_the_agent_and_draws_a_validated_scene(demo, monkeypatch):
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"tool": "open_lesson", "args": {"card": "bst_search_insert", "level": None}, "id": "c1"}))
    r = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees"})
    assert r.status_code == 200
    out = r.json()
    assert set(out) >= {"reply", "tools", "steps", "scene", "sources", "cites"}
    assert out["reply"] and not out["fallback"]
    assert [t["name"] for t in out["tools"]] == ["open_lesson"]
    assert out["tools"][0]["result"] == {"preparing": True, "card": "bst_search_insert"}
    steps = {s["name"]: s for s in out["steps"]}
    assert steps["board_scene"]["result"]["picked_by"] == "agent"
    assert steps["board_scene"]["result"]["source"] == "stock"  # the fake model never writes a scene
    scene = out["scene"]
    assert scene["skill_id"] == "bst_search_insert"
    names = [b["name"] for b in scene["beats"]]
    assert names[0] == "placement" and names[-1] == "transfer"
    draw = scene["beats"][0]["commands"][1]
    assert draw["command"] == "board_draw" and draw["data"]["component"] == "tree"
    ask = scene["beats"][0]["commands"][-1]
    assert ask["command"] == "board_ask" and "right of 6" in [o["label"] for o in ask["options"]]
    wire = json.dumps(scene)
    assert not re.search(r'"(?:answer(?:_key)?|correct|value|solution)"\s*:', wire)
    for src in out["sources"]:
        assert src["id"] and src["title"]

    # grading is code on the server, and every answer is recorded on the session
    sid = scene["session_id"]
    pick = next(o["id"] for o in ask["options"] if o["label"] == "left of 1")
    wrong = demo.post("/demo/board/answer", json={"session_id": sid, "beat": 0, "response": pick}).json()
    assert wrong["correct"] is False and wrong["answer_label"] == "right of 6"
    right = demo.post("/demo/board/answer", json={"session_id": sid, "beat": 0, "response": wrong["answer"]}).json()
    assert right["correct"] is True and [a["correct"] for a in right["record"]] == [False, True]
    assert demo.post("/demo/board/answer", json={"session_id": sid, "beat": 1, "response": "x"}).status_code == 409
    assert demo.post("/demo/board/answer", json={"session_id": "0" * 32, "beat": 0, "response": "x"}).status_code == 404


def test_without_a_tool_call_ground_picks_the_scene(demo, monkeypatch):
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    out = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me BST search and insert"}).json()
    assert out["tools"] == []
    steps = {s["name"]: s for s in out["steps"]}
    assert "ground" in steps
    if out["scene"]:  # ground resolved a skill with a Board scene
        assert steps["board_scene"]["result"]["picked_by"] == "ground"
        assert out["scene"]["beats"][0]["name"] == "placement"


def test_a_failing_agent_still_answers(demo, monkeypatch):
    from prototype.api.plux import agent

    def boom(lane):
        raise RuntimeError("no model")

    monkeypatch.setattr(agent, "_default_model", boom)
    r = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees"})
    assert r.status_code == 200 and r.json()["reply"]
