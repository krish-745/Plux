"""6.4 (1 Dec): Adobe's evaluation cases that had gaps. Case 8: a request with no valid plan is refused in words and
leaves the student as they were (it used to raise a 500 and save the impossible limit). Cases 5 and 6: a score for one
topic, on copies made from the same snapshot."""

from __future__ import annotations

from uuid import uuid4

import pytest
from ortools.sat.python import cp_model
from psycopg import sql

from experiments.prototype_1_3.tests.test_adobe_rehearsal import SID, setup_world
from prototype.api import db
from prototype.api.engine import P1Store


@pytest.fixture
def registered_world(client, tmp_path, monkeypatch):
    # The shared catalogue can seed an empty registration. Stage a fixed three-credit course in Postgres.
    schema = f"t131_{uuid4().hex}"
    try:
        w, _ = setup_world(tmp_path, monkeypatch, course_semester=1,
                           store_factory=lambda graph, calib: P1Store(graph, calib, schema=schema))
        w.buddy.initial_plan(SID)
        assert w.profile(SID).registered_courses == ["SYN101"]
        yield w
    finally:
        with db.connect() as conn:
            conn.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


def _sem(client, sid):
    return client.get(f"/api/students/{sid}/plan/semester").json()


def _blocked(response, status, rule):
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"error", "detail"} and body["error"] == "blocked"
    detail = body["detail"]
    assert set(detail) == {"blocked_by", "rule_text", "nearest"}
    assert rule in detail["blocked_by"].split(", ")
    assert detail["rule_text"]
    return detail


def _snapshot(w):
    return [w.store.db.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall()
            for table in ("students", "plan_versions", "student_skill_state", "evidence_log")]


def test_an_infeasible_limit_is_refused_and_leaves_the_student_usable(client, registered_world):
    before = _snapshot(registered_world)
    r = client.post(f"/api/students/{SID}/profile", json={"credit_headroom": 0})
    _blocked(r, 409, "CREDIT_CAP_S1")
    assert _snapshot(registered_world) == before
    ok = client.post(f"/api/students/{SID}/profile", json={"hours_per_week": 6})
    assert ok.status_code == 200


def test_an_impossible_credit_limit_comes_with_the_best_valid_one(client, registered_world):
    """PS rubric (Adaptation): say a request is not possible, and offer the best valid option."""
    before = _snapshot(registered_world)
    path = f"/api/students/{SID}/profile"
    for cap in (0, 2):
        r = client.post(path, json={"credit_headroom": cap})
        assert _blocked(r, 409, "CREDIT_CAP_S1")["nearest"] == "3 credits"
        assert _snapshot(registered_world) == before
    assert client.post(path, json={"credit_headroom": 3}).status_code == 200


def test_goal_solver_unknown_leaves_persisted_state_unchanged(client, registered_world, monkeypatch):
    before = _snapshot(registered_world)
    monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
    r = client.post(f"/api/students/{SID}/goal", json={"goal_id": "SYN_GOAL"})
    assert _blocked(r, 503, "solver_unknown")["nearest"] is None
    assert _snapshot(registered_world) == before


def test_weak_and_strong_scores_from_the_same_snapshot(client):
    sid = "S028"
    wk = client.get(f"/api/students/{sid}/plan/week").json()
    topic = next(b["topic"] for b in wk["blocks"] if b["assessed"] > 0)
    v0 = _sem(client, sid)["version"]
    r = client.post("/api/admin/lab/assess", json={"student_id": sid, "topic": topic, "score": 0, "better": 100})
    assert r.status_code == 200
    o = r.json()
    assert o["score"]["skill"]["belief"] < o["better"]["skill"]["belief"]
    assert _sem(client, sid)["version"] == v0  # copies only: the real student is untouched


def test_elective_slots_can_be_reduced(client):
    r = client.patch("/api/admin/edit/student/S028", json={"remaining_open_electives": 0})
    assert r.status_code == 200, r.text
