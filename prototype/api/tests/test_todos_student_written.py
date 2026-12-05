"""A student-written to-do: saved, listed, scoped to the student, and never evidence."""

import pytest

from prototype.api import db
from prototype.api.tests.test_outside_check import _ok

SID = "S028"
OTHER = "S029"


def _url(sid, tail=""):
    return f"/api/students/{sid}/todos{tail}"


@pytest.fixture
def own(client, monkeypatch):
    monkeypatch.setenv("P1_TODOS", "demo")
    _ok(client.post("/api/admin/reset"))
    return client


def test_create_then_list_marks_it_student_written(own):
    made = _ok(own.post(_url(SID), json={"text": "  Email   the   registrar  "}))["todo"]
    assert made["text"] == "Email the registrar"
    assert (made["kind"], made["origin"], made["status"]) == ("own", "student", "accepted")
    assert made["counts_as_evidence"] is False
    assert [t["id"] for t in _ok(own.get(_url(SID)))["own"]] == [made["id"]]
    with db.cursor() as cur:
        cur.execute("SELECT origin, own_text FROM p1_todos WHERE id=%s", (made["id"],))
        assert dict(cur.fetchone()) == {"origin": "student", "own_text": "Email the registrar"}


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "   "}, {"text": "x" * 141}, {"text": "ok", "status": "done"}])
def test_bad_bodies_are_422(own, body):
    assert own.post(_url(SID), json=body).status_code == 422


def test_another_student_cannot_see_or_change_it(own):
    made = _ok(own.post(_url(SID), json={"text": "Buy a notebook"}))["todo"]
    assert _ok(own.get(_url(OTHER)))["own"] == []
    assert own.post(_url(OTHER, f"/{made['id']}/done")).status_code == 404


def test_done_and_remove_work_and_wrong_moves_are_409(own):
    a = _ok(own.post(_url(SID), json={"text": "Read chapter one"}))["todo"]["id"]
    b = _ok(own.post(_url(SID), json={"text": "Call home"}))["todo"]["id"]
    assert _ok(own.post(_url(SID, f"/{a}/done")))["todo"]["status"] == "done"
    assert own.post(_url(SID, f"/{a}/skip"), json={"reason": "other"}).status_code == 409
    assert _ok(own.post(_url(SID, f"/{b}/skip"), json={"reason": "other"}))["todo"]["status"] == "skipped"
    assert [t["id"] for t in _ok(own.get(_url(SID)))["own"]] == [a]


def test_refresh_returns_it_and_it_never_counts_toward_the_plan_cap(own):
    made = _ok(own.post(_url(SID), json={"text": "Tidy my desk"}))["todo"]
    ready = _ok(own.post(_url(SID, "/refresh")))
    assert [t["id"] for t in ready["own"]] == [made["id"]]
    assert made["id"] not in [c["id"] for c in ready["coming_up"]]
