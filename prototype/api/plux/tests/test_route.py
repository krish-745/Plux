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


def test_client_page_cannot_switch_off_the_claim_check(monkeypatch):
    from prototype.api.plux import agent

    checked = []
    monkeypatch.setattr(agent.claims, "check", lambda s, ctx: checked.append(s) or False)
    ev = _events(_client(monkeypatch).post("/api/plux/turn", json={
        "student_id": "S001", "text": "what next", "page": {"screen": "today", "demo_off_notes": True}}))
    assert checked, "claims.check must still run when the page carries demo_off_notes"
    assert ev[-1]["type"] == "done"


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
