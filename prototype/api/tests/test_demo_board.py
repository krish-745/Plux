"""DEMO-BOARD: the one-page Board demo. Off by default; on, a turn runs the real agent loop, ground() and the Board
runtime, and returns {reply, tools, steps, scene, sources}. Grading stays on the server."""
from __future__ import annotations

import json
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class Script:
    """Plays back agent steps, then a closing line. Keeps every call's messages."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.seen = []

    def next(self, offered, messages=None):
        self.seen.append(messages or [])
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
    assert steps["board_scene"]["result"]["picked_by"] == "agent_show"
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
        assert steps["board_scene"]["result"]["picked_by"] in ("ground", "ground_near")
        assert out["scene"]["beats"][0]["name"] == "placement"


def test_a_failing_agent_still_answers(demo, monkeypatch):
    from prototype.api.plux import agent

    def boom(lane):
        raise RuntimeError("no model")

    monkeypatch.setattr(agent, "_default_model", boom)
    r = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees"})
    assert r.status_code == 200 and r.json()["reply"]


def test_the_conversation_reaches_the_agent_and_the_panel_explains_the_turn(demo, monkeypatch):
    from prototype.api.plux import agent

    first = Script({"tool": "open_lesson", "args": {"card": "fcfs_sjf_srtf", "level": None}, "id": "c1"})
    monkeypatch.setattr(agent, "_default_model", lambda lane: first)
    one = demo.post("/demo/board/turn", json={"text": "What is a CPU job scheduling problem?"}).json()
    conv = one["conversation_id"]
    assert one["scene"]["skill_id"] == "fcfs_sjf_srtf" and one["board"]["skill"] == "fcfs_sjf_srtf"
    titles = [m["title"] for m in one["made"]]
    assert titles[0] == "What Plux was given" and "Which topic the Board drew" in titles and "The scene" in titles
    assert "first turn" in one["made"][0]["text"]

    second = Script()
    monkeypatch.setattr(agent, "_default_model", lambda lane: second)
    two = demo.post("/demo/board/turn", json={"text": "Show me another example", "conversation_id": conv}).json()
    assert two["conversation_id"] == conv
    sent = json.dumps(second.seen[0])
    assert "What is a CPU job scheduling problem?" in sent  # the earlier turn went in as history
    assert "last 2 messages" in two["made"][0]["text"]

    # a fresh conversation id starts with no history
    third = Script()
    monkeypatch.setattr(agent, "_default_model", lambda lane: third)
    demo.post("/demo/board/turn", json={"text": "Show me another example", "conversation_id": "a" * 32})
    assert "What is a CPU job scheduling problem?" not in json.dumps(third.seen[0])


def test_a_relation_question_checks_the_link_instead_of_reteaching(demo, monkeypatch):
    from prototype.api import demo_board
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"tool": "open_lesson", "args": {"card": "fcfs_sjf_srtf", "level": None}, "id": "c1"}))
    conv = demo.post("/demo/board/turn", json={"text": "What is a CPU job scheduling problem?"}).json()["conversation_id"]

    asked = Script({"tool": "open_lesson", "args": {"card": "bst_search_insert", "level": None}, "id": "c2"},
                   {"text": "Your notes don't link scheduling and search trees."})
    monkeypatch.setattr(agent, "_default_model", lambda lane: asked)
    monkeypatch.setattr(demo_board, "_link", lambda a, b: {"linked": False, "kind": "none", "path": [],
                                                            "notes": [], "path_names": []})
    out = demo.post("/demo/board/turn", json={"text": "How is the job linked to the binary search tree?",
                                              "conversation_id": conv}).json()
    assert "relates to something else" in json.dumps(asked.seen[0])  # Plux was told to answer the link
    rel = out["relation"]
    assert rel["a"] == "fcfs_sjf_srtf" and rel["b"] == "bst_search_insert" and rel["linked"] is False
    assert out["scene"] is None  # no fresh BST lesson
    assert out["board"]["skill"] == "fcfs_sjf_srtf"  # the Board's topic stays
    assert any(m["title"] == "Is there a real link?" and "no link" in m["text"] for m in out["made"])


def test_link_check_finds_a_prerequisite_path(client):
    from prototype.api.demo_board import _link

    r = _link("bst_delete", "bst_search_insert")  # bst_delete requires bst_search_insert in the seed graph
    assert r["linked"] and r["path"][0] == "bst_delete" and r["path"][-1] == "bst_search_insert"
