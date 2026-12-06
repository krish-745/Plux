"""GET /api/students answers from profiles alone: goal readiness (an evidence replay per student) only on request."""

from __future__ import annotations

from prototype.api import views


def test_the_list_never_replays_evidence(client, monkeypatch):
    def slow(w, sid):
        raise AssertionError("the list computed readiness")

    monkeypatch.setattr(views, "readiness", slow)
    r = client.get("/api/students")
    assert r.status_code == 200
    rows = r.json()
    assert rows and all("readiness" not in x for x in rows)
    assert {"id", "name", "programme", "year", "semester", "goal", "weekly_hours"} <= set(rows[0])


def test_readiness_comes_on_request(client, monkeypatch):
    monkeypatch.setattr(views, "readiness", lambda w, sid: {"goal_id": "g", "proven_share": 0.5})
    rows = client.get("/api/students", params={"readiness": 1}).json()
    assert rows and all(x["readiness"]["proven_share"] == 0.5 for x in rows)
