from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from professor.llm.door import ModelDoor
from professor.server import create_app

from .conftest import MODEL_A, MODEL_B, Recorder, fake_response


@pytest.fixture
def client(settings, store, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    door = ModelDoor(settings, store, completion_fn=Recorder(fake_response("from the model")),
                     sleep_fn=lambda _: None)
    return TestClient(create_app(settings, store, door))


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_models_lists_allowed_models_and_never_the_key(client, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-secret-value")
    body = client.get("/api/lab/models").json()
    assert body["models"] == [MODEL_A, MODEL_B] and body["default"] == MODEL_A
    assert body["key_present"] is True
    assert "sk-or-secret-value" not in str(body)


def test_send_prompt_returns_reply_and_is_logged(client):
    r = client.post("/api/lab/llm", json={"user": "explain recursion"}).json()
    assert r["ok"] and r["text"] == "from the model" and r["model"] == MODEL_A
    log = client.get("/api/lab/calls").json()
    assert log["calls"][0]["id"] == r["call_id"] and log["today"]["calls"] == 1


def test_send_with_fake_model(client):
    r = client.post("/api/lab/llm", json={"user": "hello", "fake": True}).json()
    assert r["ok"] and r["fake"]


def test_empty_prompt_is_rejected(client):
    assert client.post("/api/lab/llm", json={"user": ""}).status_code == 422


def test_reference_set_list_replace_delete(client):
    client.put("/api/lab/references/recursion-lesson", json={"kind": "llm", "payload": {"text": "v1"}})
    client.put("/api/lab/references/recursion-lesson", json={"kind": "llm", "payload": {"text": "v2"}})
    refs = client.get("/api/lab/references").json()
    assert list(refs) == ["recursion-lesson"] and refs["recursion-lesson"]["payload"]["text"] == "v2"
    assert client.delete("/api/lab/references/recursion-lesson").status_code == 200
    assert client.delete("/api/lab/references/recursion-lesson").status_code == 404


def test_reset_needs_confirmation(client):
    assert client.post("/api/lab/reset", json={"scope": "everything"}).status_code == 400


def test_reset_everything_wipes_log_and_cache_but_keeps_references(client, store):
    client.post("/api/lab/llm", json={"user": "q"})
    client.put("/api/lab/references/t1", json={"kind": "llm", "payload": {"text": "keep me"}})
    out = client.post("/api/lab/reset", json={"scope": "everything", "confirm": True}).json()
    counts = {d["step"]: d["count"] for d in out["done"]}
    assert counts["model call log"] == 1 and counts["model answer cache"] == 1
    assert out["references_kept"] is True
    assert client.get("/api/lab/calls").json()["calls"] == []
    assert "t1" in client.get("/api/lab/references").json()


def test_reset_can_also_clear_references(client):
    client.put("/api/lab/references/t1", json={"kind": "llm", "payload": {}})
    out = client.post("/api/lab/reset",
                      json={"scope": "everything", "confirm": True, "clear_references": True}).json()
    assert out["references_kept"] is False and client.get("/api/lab/references").json() == {}


def test_reset_students_wipes_conversations_and_keeps_the_call_log(client):
    client.post("/api/lab/llm", json={"user": "q"})
    out = client.post("/api/lab/reset", json={"scope": "students", "confirm": True}).json()
    assert out["done"] == [{"step": "conversations", "count": 0}] and out["note"] is None
    assert len(client.get("/api/lab/calls").json()["calls"]) == 1


def test_reset_rejects_unknown_scope(client):
    assert client.post("/api/lab/reset", json={"scope": "all", "confirm": True}).status_code == 400
