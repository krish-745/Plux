"""Dev tools (integration 3.14): read what onboarding set for a student, and delete an onboarded student so the
flow can start again from nothing. Seed students are refused."""

from __future__ import annotations

from prototype.api.tests.test_onboarding import _finish, _start


def test_onboarding_read_then_delete_removes_the_student_everywhere(client):
    d = _start(client, claims={})
    assert client.post(f"/api/onboarding/{d}/check/skip").status_code == 200  # the check isn't what this tests
    sid = _finish(client, d)["student_id"]

    r = client.get(f"/api/admin/students/{sid}/onboarding")
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["seed"] is False and got["draft_id"] and got["finished_at"]
    assert {"who", "background", "goals", "time"} <= set(got["facts"])
    assert got["profile"]["goal_id"] == "GOAL_SDE"

    r = client.delete(f"/api/admin/students/{sid}")
    assert r.status_code == 200, r.text
    removed = r.json()["removed"]
    assert removed.get("p1_onboarding") == 1 and removed.get("engine.students") == 1

    assert sid not in {s["id"] for s in client.get("/api/admin/students").json()["students"]}
    assert client.get(f"/api/admin/students/{sid}/onboarding").status_code == 404
    assert client.delete(f"/api/admin/students/{sid}").status_code == 404


def test_dev_today_controls_fill_and_clear_waiting_on_you(client):
    d = _start(client, claims={})
    assert client.post(f"/api/onboarding/{d}/check/skip").status_code == 200
    sid = _finish(client, d)["student_id"]
    base = f"/api/admin/students/{sid}/dev"

    r = client.post(f"{base}/nudge", json={"text": "A test nudge"})
    assert r.status_code == 200, r.text
    assert "A test nudge" in [n["text"] for n in client.get(f"/api/students/{sid}/nudges").json()]

    r = client.post(f"{base}/proposal", json={"kind": "set_hours", "payload": {"hours_per_week": 10}})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "proposed", r.json()
    assert len(client.get(f"/api/students/{sid}/proposals").json()) == 1

    r = client.post(f"{base}/clear-today")
    assert r.status_code == 200 and r.json() == {"nudges": 1, "proposals": 1}, r.text
    assert client.get(f"/api/students/{sid}/nudges").json() == []
    assert client.get(f"/api/students/{sid}/proposals").json() == []

    before = client.get(f"/api/students/{sid}/today").json()["day"]
    assert client.post(f"/api/students/{sid}/clock/advance", json={"days": 7}).status_code == 200
    assert client.get(f"/api/students/{sid}/today").json()["day"] >= before + 7 - 0.01

    assert client.post(f"{base}/proposal", json={"kind": "change_goal", "payload": {}}).status_code == 422
    assert client.post("/api/admin/students/NOPE/dev/clear-today").status_code == 404


def test_dev_arena_levels_set_and_clear(client):
    sid = client.get("/api/admin/students").json()["default"]
    base = f"/api/admin/students/{sid}/dev"
    r = client.post(f"{base}/arena-run", json={"axes": {"Problem solving": 3, "Speed": 1}})
    assert r.status_code == 200, r.text
    levels = client.get(f"/api/students/{sid}/arena").json()["levels"]
    assert levels["Problem solving"]["level"] == 3 and levels["Speed"]["level"] == 1
    assert client.post(f"{base}/arena-run", json={"axes": {"Speed": 9}}).status_code == 422
    assert client.delete(f"{base}/arena-runs").json()["removed"] == 1
    assert "Speed" not in client.get(f"/api/students/{sid}/arena").json()["levels"]


def test_a_seed_student_cannot_be_deleted(client):
    seed = client.get("/api/admin/students").json()["default"]
    r = client.delete(f"/api/admin/students/{seed}")
    assert r.status_code == 409
    assert client.get(f"/api/admin/students/{seed}/onboarding").json()["seed"] is True
