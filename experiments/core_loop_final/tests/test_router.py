"""HTTP routes through FastAPI's TestClient, on a throwaway Postgres schema (skips without Postgres)."""

import os
import uuid

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
psycopg = pytest.importorskip("psycopg")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from experiments.core_loop_final.router import router  # noqa: E402
from experiments.core_loop_final.store import PgStore, connect  # noqa: E402

BASE = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"


@pytest.fixture
def client(monkeypatch):
    try:
        conn = connect(BASE)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres: {exc}")
    schema = f"clapi_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")  # public holds the read-only kg_* tables
    PgStore(conn).migrate()
    sep = "&" if "?" in BASE else "?"
    monkeypatch.setenv("DATABASE_URL", f"{BASE}{sep}options=-csearch_path%3D{schema}%2Cpublic")
    app = FastAPI()
    app.include_router(router)
    try:
        yield TestClient(app)
    finally:
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


def test_register_next_answer_state(client):
    items = [{"id": f"p{i}", "skill_id": "s", "family": f"f{i % 3}", "format": "numeric", "difficulty": 1 + i % 10}
             for i in range(12)] + [{"id": "h0", "skill_id": "s", "family": "h", "format": "numeric", "difficulty": 5,
                                     "split": "holdout"}]
    r = client.post("/api/core-loop/items", json=items)
    assert r.status_code == 200 and r.json()["new"] == 13
    d = client.get("/api/core-loop/A/next", params={"skill_id": "s"}).json()
    assert d["mode"] == "practice" and d["model"] == "lkt" and d["item_id"].startswith("p")
    body = {"event_id": "e1", "skill_id": "s", "item_id": d["item_id"], "mode": "practice",
            "first_correct": True, "final_correct": True}
    r = client.post("/api/core-loop/A/answer", json=body)
    assert r.status_code == 200 and r.json()["status"] == "practising"
    assert client.post("/api/core-loop/A/answer", json=body).json()["duplicate"] is True
    assert client.get("/api/core-loop/A/state", params={"skill_id": "s"}).json()["answers"] == 1
    assert client.get("/api/core-loop/A/reviews").json() == []
    bad = dict(body, event_id="e2", item_id="nope")
    assert client.post("/api/core-loop/A/answer", json=bad).status_code == 422
    nightly = client.post("/api/core-loop/admin/nightly").json()
    assert set(nightly) == {"calibrate_items", "refit_fsrs", "refit_lkt", "gate"}


def test_behaviour_route_summarises_answers(client):
    items = [{"id": f"p{i}", "skill_id": "s", "family": f"f{i % 3}", "format": "numeric", "difficulty": 1 + i % 10}
             for i in range(12)]
    client.post("/api/core-loop/items", json=items)
    d = client.get("/api/core-loop/B/next", params={"skill_id": "s"}).json()
    body = {"event_id": "b1", "skill_id": "s", "item_id": d["item_id"], "mode": "practice",
            "first_correct": False, "final_correct": True, "hints_before_first": 1, "active_ms": 60000}
    assert client.post("/api/core-loop/B/answer", json=body).status_code == 200
    out = client.get("/api/core-loop/B/behaviour").json()
    assert out["totals"]["answers"] == 1 and out["totals"]["hint_share"] == 1.0
    assert out["totals"]["active_minutes"] == 1.0 and out["per_skill"][0]["skill_id"] == "s"
    assert out["pace"] == {"questions_to_prove": None, "minutes_to_prove": None, "n_proven": 0}
