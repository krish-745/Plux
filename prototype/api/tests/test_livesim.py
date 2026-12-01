"""Live journey: simulated weeks land on the real student's screens, and undo puts everything back."""

from __future__ import annotations

from prototype.api.engine import world


def _sid():
    w = world()
    for sid in w.student_ids:
        if w.is_seed(sid) and w.latest(sid)[1].get("week", {}).get("blocks"):
            return sid
    raise AssertionError("no seed student with a week plan")


def test_live_weeks_reach_the_student_and_undo_restores(client):
    client.post("/api/admin/reset")
    sid = _sid()
    before = client.get(f"/api/students/{sid}/today").json()
    assert client.get(f"/api/students/{sid}/plan/past").json()["weeks"] == []

    r = client.post(f"/api/admin/live/{sid}", json={"weeks": 2, "pattern": "varied"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert len(out["weeks"]) == 2 and out["day"] == before["day"] + 14

    # the student's own screens see it: the clock, the plan version, past weeks with outcomes, points
    today = client.get(f"/api/students/{sid}/today").json()
    assert today["day"] == out["day"]
    past = client.get(f"/api/students/{sid}/plan/past").json()["weeks"]
    assert [p["week"] for p in past] == [2, 1]
    statuses = {b["status"] for p in past for b in p["blocks"]}
    assert statuses <= {"done", "partial", "failed", "missed"} and len(statuses) >= 2
    assert all("quality" not in p for p in past)  # a student never sees "weak week"
    assert client.get(f"/api/students/{sid}/progress").json()["points"] > 0
    assert client.get(f"/api/students/{sid}/plan/week").json()["version"] == out["version"] > 1

    u = client.post(f"/api/admin/live/{sid}/undo")
    assert u.status_code == 200, u.text
    assert u.json()["day"] == before["day"]
    assert client.get(f"/api/students/{sid}/plan/past").json()["weeks"] == []
    assert client.get(f"/api/students/{sid}/progress").json()["points"] == 0
    assert client.get(f"/api/students/{sid}/plan/week").json()["version"] == 1
    assert client.post(f"/api/admin/live/{sid}/undo").status_code == 404


def test_live_refuses_copies_and_bad_input(client):
    sid = _sid()
    assert client.post(f"/api/admin/live/{sid}~ff", json={"weeks": 1}).status_code in (400, 404)
    assert client.post(f"/api/admin/live/{sid}", json={"weeks": 9}).status_code == 422
    assert client.post(f"/api/admin/live/{sid}", json={"pattern": "lazy"}).status_code == 422


def test_undo_refuses_after_real_answer(client):
    client.post("/api/admin/reset")
    sid = _sid()
    r = client.post(f"/api/admin/live/{sid}", json={"weeks": 1, "pattern": "strong"})
    assert r.status_code == 200, r.text

    w = world()
    from prototype.api.engine import ACTIVITY_SIGNAL
    from prototype.api.views import ASSESSED

    _, plan = w.latest(sid)
    target = None
    for b in plan.get("week", {}).get("blocks", []):
        for it in b["items"]:
            if it["activity"] in ASSESSED and it["activity"] in ACTIVITY_SIGNAL:
                target = (b["micro"], it)
                break
        if target:
            break
    assert target is not None, "no assessed item in plan after live run"
    micro, it = target
    w.submit_block(sid, micro, [{"item": it, "correct": True, "attempts": 1, "minutes": float(it["minutes"])}])
    events_after_answer = len(w.store.events(sid))

    u = client.post(f"/api/admin/live/{sid}/undo")
    assert u.status_code == 409, u.text
    assert u.json() == {"detail": "the student answered after this run; undo would delete their answers"}
    assert len(w.store.events(sid)) == events_after_answer
