"""6.4 (1 Dec): Adobe's evaluation cases that had gaps. Case 8: a request with no valid plan is refused in words and
leaves the student as they were (it used to raise a 500 and save the impossible limit). Cases 5 and 6: a score for one
topic, on copies made from the same snapshot."""

from __future__ import annotations


def _sem(client, sid):
    return client.get(f"/api/students/{sid}/plan/semester").json()


def test_an_infeasible_limit_is_refused_and_leaves_the_student_usable(client):
    sid = "S004"
    v0 = _sem(client, sid)["version"]
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": 0})
    assert r.status_code == 422 and "No valid plan exists" in r.json()["detail"]
    assert _sem(client, sid)["version"] == v0  # nothing moved
    ok = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 6})  # and the student still plans
    assert ok.status_code == 200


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
