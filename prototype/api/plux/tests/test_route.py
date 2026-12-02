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
