"""POST /api/plux/turn streams the contract's events (v2-contracts §3.1), in fake mode with no key."""
from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.plux.router import router


def _events(r) -> list[dict]:
    return [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def _client(monkeypatch) -> TestClient:
    monkeypatch.setenv("LLM_FAKE", "1")
    for k in ("LLM_API_KEY", "OPENROUTER_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_main_turn_streams_text_then_done(monkeypatch):
    r = _client(monkeypatch).post("/api/plux/turn", json={"student_id": "S001", "text": "what next",
                                                           "page": {"screen": "today"}})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    ev = _events(r)
    assert ev[0]["type"] == "status" and ev[-1]["type"] == "done"
    assert any(e["type"] == "text" for e in ev)
    assert ev[-1]["lane"] == "main" and ev[-1]["fallback"] is False
    assert ev[-1]["source"] == "fake" and ev[-1]["fake"] is True  # 6 Dec (audit): as the cutover's reply says


def test_done_says_where_the_reply_came_from(monkeypatch):
    from prototype.api.plux import router as plux_router

    monkeypatch.delenv("LLM_FAKE", raising=False)
    assert plux_router._source(False) == {"source": "agent", "fake": False}
    assert plux_router._source(True) == {"source": "fallback", "fake": False}
    monkeypatch.setenv("LLM_FAKE", "1")
    assert plux_router._source(False) == {"source": "fake", "fake": True}


def test_side_turn_ends_with_resume(monkeypatch):
    ev = _events(_client(monkeypatch).post("/api/plux/turn", json={
        "student_id": "S001", "text": "what is a stack", "lane": "side", "page": {"screen": "board", "beat": "b2"}}))
    kinds = [e["type"] for e in ev]
    assert kinds[-2:] == ["resume", "done"] and ev[-1]["lane"] == "side"


def test_bad_lane_is_422(monkeypatch):
    r = _client(monkeypatch).post("/api/plux/turn", json={"student_id": "S001", "text": "x", "lane": "roleplay"})
    assert r.status_code == 422


def test_abuse_gets_the_fixed_line_and_no_model(monkeypatch):
    ev = _events(_client(monkeypatch).post("/api/plux/turn", json={"student_id": "S001", "text": "you are so sexy"}))
    said = "".join(e["delta"] for e in ev if e["type"] == "text")
    assert said.strip() == "That's not okay. I'm here for your plan."


def test_mounted_on_the_base_app():
    """T108: the base app serves Plux beside the Professor, which stays until cut-over (T151)."""
    from prototype.api.main import app
    paths = set(app.openapi()["paths"])  # FastAPI 0.165 mounts included routers lazily, so app.routes can't tell
    assert "/api/plux/turn" in paths and "/api/professor/turn" in paths


def test_role_play_over_the_route_streams_its_state_and_ends_on_end(monkeypatch):
    from prototype.api.plux import lanes, modality, roleplay
    monkeypatch.setenv(lanes.FLAG, "1")
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store())
    c = _client(monkeypatch)
    sid = modality.start("S001", "GOAL_QUANT", "M5", None, "")["session_id"]
    page = {"modality_session": sid, "kind": "M5"}
    ev = _events(c.post("/api/plux/turn", json={"student_id": "S001", "text": "ready", "page": page}))
    rp = [e for e in ev if e["type"] == "roleplay"]
    assert rp and rp[0]["status"] == "live" and rp[0]["turns_left"] == 11 and ev[-1]["lane"] == "roleplay"
    ev = _events(c.post("/api/plux/turn", json={"student_id": "S001", "text": "", "page": page, "end": True}))
    rp = [e for e in ev if e["type"] == "roleplay"][0]
    assert rp["status"] == "ended" and rp["end_reason"] == "student" and rp["grade"]["call_type"] == "grade_open"


def test_the_route_reads_a_null_goal_as_the_talk_front_door(monkeypatch):
    from prototype.api.plux import lanes
    monkeypatch.setenv(lanes.FLAG, "1")
    ev = _events(_client(monkeypatch).post("/api/plux/turn", json={
        "student_id": "S001", "text": "no idea what I want", "page": {"screen": "today", "goal": None}}))
    assert ev[-1]["lane"] == "talk"


def test_done_carries_the_context_room_and_what_was_remembered():
    from prototype.api.plux.agent import remembered
    from prototype.api.plux.router import room

    assert room(None) is None and room({"cap": 0}) is None
    r = room({"total_tokens": 9000, "cap": 50000, "sees": ["card", "plan"], "gathered": True, "sections": {}})
    assert r == {"used": 9000, "cap": 50000, "sees": ["card", "plan"], "gathered": True}
    staged = [{"kind": "memory", "status": "active", "name": "exam", "description": "Has a viva on Friday"},
              {"kind": "memory", "status": "active", "name": "x", "description": "refused one"},
              {"kind": "plan", "status": "staged"}]
    rows = [{"kind": "memory", "status": "active", "id": 7}, {"kind": "memory", "status": "refused"}, {"kind": "plan"}]
    assert remembered(staged, rows) == [{"id": 7, "text": "Has a viva on Friday"}]


def test_a_main_turn_done_has_the_room_keys(monkeypatch):
    ev = _events(_client(monkeypatch).post("/api/plux/turn", json={"student_id": "S001", "text": "what next",
                                                                   "page": {"screen": "today"}}))
    done = ev[-1]
    assert "context" in done and "remembered" in done and "thread_id" in done  # None without a database
    if done["context"]:
        assert done["context"]["cap"] > 0 and done["context"]["used"] > 0 and isinstance(done["context"]["sees"], list)
