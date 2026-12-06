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
    assert r.status_code == 200 and "CREDIT_CAP_S" in r.json()["detail"]["blocked_by"], r.text
    assert _sem(client, sid)["version"] == v0  # nothing moved
    ok = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 6})  # and the student still plans
    assert ok.status_code == 200


def test_an_impossible_credit_limit_comes_with_the_best_valid_one(client, registered_extra_course):
    """PS rubric (Adaptation): say a request is not possible, and offer the best valid option."""
    sid = registered_extra_course
    v0 = _sem(client, sid)["version"]
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": 0})
    assert r.status_code == 200 and r.json()["error"] == "blocked", r.text
    near = int(r.json()["detail"]["nearest"].split()[0])
    assert _sem(client, sid)["version"] == v0  # the search ran on copies only
    if near > 1:
        assert client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near - 1}).json()["error"] == "blocked"
    assert "error" not in client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near}).json()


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


def test_required_elective_slots_cannot_be_removed(client):
    sid = "S037"
    w = world()
    before = (w.profile(sid), w.latest(sid), client.get(f"/api/students/{sid}/plan/week").json())
    r = client.patch(f"/api/admin/edit/student/{sid}", json={"remaining_open_electives": 0})
    assert r.status_code == 422 and "IDE elective" in r.json()["detail"], r.text
    assert (w.profile(sid), w.latest(sid), client.get(f"/api/students/{sid}/plan/week").json()) == before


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
    from prototype.api.onboarding import nearest_headroom

    sid = registered_two_extra_courses
    v0 = _sem(client, sid)["version"]
    w = world()
    proposed = w.profile(sid).model_copy(update={"next_sem_credit_headroom": 0})
    near = nearest_headroom(w, proposed, w.store.planning_states(sid))
    assert near is not None and near >= 2, near
    r = client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near - 1})
    assert r.status_code == 200 and r.json()["detail"]["nearest"] == f"{near} credits", r.text
    assert _sem(client, sid)["version"] == v0
    assert "error" not in client.post(f"/api/students/{sid}/profile", json={"credit_headroom": near}).json()
