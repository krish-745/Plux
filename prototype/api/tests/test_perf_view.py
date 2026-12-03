"""V8 through the API: request ids and timing rows, calls attributed to a student and a session, GET /api/admin/cost."""

from __future__ import annotations

import pytest

from prototype.api import db, llm, perf


@pytest.fixture
def fake_door(monkeypatch):
    """A fake model for this test only (the session fixture runs with no model, so every reply is a template)."""
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setattr(llm, "_llm", None)
    yield llm.get_llm()


def _sid(client) -> str:
    return client.get("/api/students").json()[0]["id"]


def test_every_api_response_has_a_request_id_and_a_timing_row(client):
    r = client.get("/api/students")
    rid = r.headers["X-Request-Id"]
    assert perf.flush()
    with db.cursor() as cur:
        cur.execute("SELECT route, method, status, total_ms, model_calls FROM p1_request_perf WHERE request_id=%s", (rid,))
        row = cur.fetchone()
    assert row and row["route"] == "/api/students" and row["method"] == "GET" and row["status"] == 200
    assert row["total_ms"] > 0 and row["model_calls"] == 0


def test_the_route_is_a_template_and_the_student_is_in_its_own_column(client):
    sid = _sid(client)
    rid = client.get(f"/api/students/{sid}/plan/week").headers["X-Request-Id"]
    assert perf.flush()
    with db.cursor() as cur:
        cur.execute("SELECT route, student_id FROM p1_request_perf WHERE request_id=%s", (rid,))
        row = cur.fetchone()
    assert row["route"] == "/api/students/{sid}/plan/week" and row["student_id"] == sid


def test_health_is_not_timed(client):
    assert "X-Request-Id" not in client.get("/api/health").headers


def test_a_failing_timing_write_never_breaks_the_request(client, monkeypatch):
    before = perf.STATS["failed"]

    monkeypatch.setattr(perf, "INSERT", "INSERT INTO no_such_table VALUES (%s)")  # the write fails inside the writer
    r = client.get("/api/students")
    assert r.status_code == 200 and perf.flush()
    assert perf.STATS["failed"] > before


def test_model_calls_are_attributed_and_the_view_counts_them(client, fake_door):
    sid = _sid(client)
    perf.flush()
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": "What is a hash table?",
                                                 "session_id": "sess-v8"})
    assert r.status_code == 200
    rid = r.headers["X-Request-Id"]
    assert perf.flush()
    rows = [x for x in fake_door.door.store.report_rows() if x["request_id"] == rid]
    for r2 in ("why did my plan change", "what should I do next"):  # a turn that reaches the model, if the first didn't
        if rows:
            break
        rid = client.post("/api/professor/turn", json={"student_id": sid, "text": r2, "session_id": "sess-v8"}
                          ).headers["X-Request-Id"]
        rows = [x for x in fake_door.door.store.report_rows() if x["request_id"] == rid]
    assert rows, "the Professor's turn made no model call to attribute"
    for x in rows:
        assert x["student_id"] == sid and x["session_id"] == "sess-v8" and x["route"] == "/api/professor/turn"
    v = client.get("/api/admin/cost").json()
    assert v["title"].startswith("Is the Professor answering well")
    for key in ("line", "tag", "calls", "by_call_type", "by_route", "requests", "by_student", "by_session", "no_student",
                "simulation_copies", "projection", "cap", "quality"):
        assert key in v
    assert v["requests"]["count"] >= 1
    assert {"asked", "answered_with_source", "declined", "fell_back"} <= set(v["quality"]["side_questions"])
    assert v["cap"]["daily_cap"] is not None and v["cap"]["left"] is not None
    prof = [r for r in v["by_route"] if r["route"] == "/api/professor/turn"]
    assert prof and prof[0]["requests"] >= 1


def test_the_view_works_with_no_model_at_all(client):
    v = client.get("/api/admin/cost?days_per_week=3").json()
    assert v["projection"]["assumptions"]["active_days_per_week"] == 3
    assert "usd_per_active_student_per_week" in v["projection"]
