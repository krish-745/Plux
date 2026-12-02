"""The ground router answers the contract shape and never 5xxs on a word-only fallback (no database needed)."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.ground import router as ground_router


def _app():
    app = FastAPI()
    app.include_router(ground_router)
    return TestClient(app)


def test_post_ground_maps_no_vector_to_words_only(monkeypatch):
    from kb import ground as kb_ground
    fake = kb_ground.Grounding(nodes=[{"id": "n"}], skills=["s"], passages=[], fallback="no_vector", ms={"embed": 600, "nodes": 10, "passages": 5})
    monkeypatch.setattr(kb_ground, "ground", lambda graphs, text, **kw: fake)
    r = _app().post("/api/ground", json={"text": "how do latches work", "k": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["fallback"] == "words_only" and body["reason"] == "no_vector" and body["skills"] == ["s"] and body["ms"]["embed"] == 600


def test_post_ground_clean_is_none(monkeypatch):
    from kb import ground as kb_ground
    monkeypatch.setattr(kb_ground, "ground", lambda graphs, text, **kw: kb_ground.Grounding(nodes=[], skills=[], passages=[], fallback=None, ms={}))
    assert _app().post("/api/ground", json={"text": "x"}).json()["fallback"] == "none"


def test_bad_k_is_422():
    assert _app().post("/api/ground", json={"text": "x", "k": 99}).status_code == 422
