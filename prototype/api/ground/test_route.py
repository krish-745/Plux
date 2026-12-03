"""The ground router answers the contract shape and never 5xxs on a word-only fallback (no database needed)."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import OperationalError

from prototype.api import config, vectors
from prototype.api.ground import router as ground_router


def _app():
    app = FastAPI()
    app.include_router(ground_router)
    return TestClient(app)


def test_post_ground_maps_no_vector_to_words_only(monkeypatch):
    from kb import ground as kb_ground
    fake = kb_ground.Grounding(
        nodes=[{"id": "n"}], skills=["s"], passages=[], fallback="no_vector", ms={"embed": 2500, "nodes": 10, "passages": 5},
    )
    monkeypatch.setattr(kb_ground, "ground", lambda graphs, text, **kw: fake)
    r = _app().post("/api/ground", json={"text": "how do latches work", "k": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["fallback"] == "words_only" and body["reason"] == "no_vector"
    assert body["skills"] == ["s"] and body["ms"]["embed"] == 2500


def test_post_ground_clean_is_none(monkeypatch):
    from kb import ground as kb_ground

    try:
        with kb_ground.db.cursor():
            pass
    except OperationalError:
        pytest.skip("Postgres not running (prototype/up.sh)")

    monkeypatch.setattr(kb_ground, "_embed", lambda text: ("fake@3", "[1,0,0]"))
    monkeypatch.setattr(kb_ground.retrieve, "find_nodes", lambda *a, **kw: {
        "hits": [{"id": "n", "level": 3}], "words": ["n"], "vec": ["n"],
    })
    monkeypatch.setattr(kb_ground.retrieve, "resolve_hits", lambda *a: {"skills": ["s"]})
    monkeypatch.setattr(kb_ground.retrieve, "passages", lambda *a, **kw: [])
    response = _app().post("/api/ground", json={"text": "x"})
    assert response.status_code == 200
    body = response.json()
    assert body["fallback"] == "none"
    assert set(body) == {"nodes", "skills", "passages", "fallback", "ms", "reason"}


@pytest.mark.parametrize(("setting", "expected_ms"), [(None, 2500), ("750", 750), ("1", 50), ("bad", 2500)])
def test_kb_and_the_message_vector_worker_share_the_embedding_timeout(monkeypatch, setting, expected_ms):
    from kb import vectors as kb_vectors

    if setting is None:
        monkeypatch.delenv("EMBED_TIMEOUT_MS", raising=False)
    else:
        monkeypatch.setenv("EMBED_TIMEOUT_MS", setting)
    monkeypatch.delenv("MEMORY_WAIT_MS", raising=False)
    calls = []

    def embed(texts, call_type, sid, timeout_s):
        calls.append(timeout_s)
        return SimpleNamespace(vectors=[[1.0]])

    monkeypatch.setattr(vectors, "enabled", lambda: True)
    monkeypatch.setattr(vectors, "_door", lambda: SimpleNamespace(embed=embed))
    vectors.forget_cache("timeout-test")
    try:
        assert vectors.message_vector("timeout-test", "sample text") == ([1.0], "hybrid")
    finally:
        vectors.forget_cache("timeout-test")

    settings = config.get_memory_settings()
    assert settings.memory_wait_ms == 150
    assert settings.embed_timeout_ms == expected_ms
    assert kb_vectors.query_timeout() == expected_ms / 1000
    assert calls == [kb_vectors.query_timeout()]


def test_bad_k_is_422():
    assert _app().post("/api/ground", json={"text": "x", "k": 99}).status_code == 422
