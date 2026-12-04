"""6.4 (1 Dec): Adobe's evaluation cases that had gaps. Case 8: a request with no valid plan is refused in words and
leaves the student as they were (it used to raise a 500 and save the impossible limit). Cases 5 and 6: a score for one
topic, on copies made from the same snapshot."""

from __future__ import annotations

import pytest

from prototype.api.engine import world


@pytest.fixture
def registered_extra_course(client, monkeypatch):
    """Synthetic registration makes zero extra-credit headroom infeasible."""
    sid = "S004"
    w = world()
    with monkeypatch.context() as patch:
        patch.setitem(w.profiles, sid, {**w.profiles[sid], "registered_courses": ["CSX29"]})
        assert client.post("/api/admin/reset").status_code == 200
        yield sid
    assert client.post("/api/admin/reset").status_code == 200


def _sem(client, sid):
    return client.get(f"/api/students/{sid}/plan/semester").json()


def test_an_infeasible_limit_is_refused_and_leaves_the_student_usable(client, registered_extra_course):
    sid = registered_extra_course
    v0 = _sem(client, sid)["version"]
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": 0})
    assert r.status_code == 422 and "No valid plan exists" in r.json()["detail"], r.text
    assert _sem(client, sid)["version"] == v0  # nothing moved
    ok = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 6})  # and the student still plans
    assert ok.status_code == 200


def test_an_impossible_credit_limit_comes_with_the_best_valid_one(client, registered_extra_course):
    """PS rubric (Adaptation): say a request is not possible, and offer the best valid option."""
    import re

    sid = registered_extra_course
    v0 = _sem(client, sid)["version"]
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": 0})
    m = re.search(r"lowest credit limit that gives a valid plan is (\d+)", r.json()["detail"])
    assert r.status_code == 422 and m, r.json()["detail"]
    assert _sem(client, sid)["version"] == v0  # the search ran on copies only
    near = int(m.group(1))
    assert client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near}).status_code == 200
    if near > 1:
        assert client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near - 1}).status_code == 422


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


@pytest.fixture
def registered_two_extra_courses(client, monkeypatch):
    """Two registered extra courses, so the lowest workable credit limit is above 1."""
    sid = "S004"
    w = world()
    with monkeypatch.context() as patch:
        patch.setitem(w.profiles, sid, {**w.profiles[sid], "registered_courses": ["CSX29", "CSX30"]})
        assert client.post("/api/admin/reset").status_code == 200
        yield sid
    assert client.post("/api/admin/reset").status_code == 200


def test_a_non_zero_infeasible_limit_names_the_computed_lowest(client, registered_two_extra_courses):
    """6.45: with the lowest workable limit at 2 or more, the limit just below it (not 0) is refused with that
    number, computed here independently with nearest_headroom; the number itself is accepted."""
    from prototype.api.onboarding import ProfileUpdate, nearest_headroom

    sid = registered_two_extra_courses
    v0 = _sem(client, sid)["version"]
    near = nearest_headroom(world(), sid, ProfileUpdate(credit_headroom=0))
    assert near is not None and near >= 2, near
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near - 1})
    assert r.status_code == 422 and f"valid plan is {near};" in r.json()["detail"], r.text
    assert _sem(client, sid)["version"] == v0
    assert client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near}).status_code == 200
