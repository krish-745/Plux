"""Onboarding by voice (2026-11-30): the lines the browser's voice may say before a student exists are stored by
reference under the draft, and only that draft can fetch them."""

from __future__ import annotations

from prototype.api import onboarding
from prototype.api.tests.test_onboarding import _start


def _first_question(client):
    d = _start(client, semester=3, claims={})
    q = client.post(f"/api/onboarding/{d}/check/next").json()
    assert not q["done"]
    return d, q


def test_a_check_question_comes_with_refs_its_own_draft_can_say(client):
    d, q = _first_question(client)
    assert q["say_refs"] and all(r.startswith(f"onb:{d}:q1") for r in q["say_refs"])
    said = [client.get(f"/api/onboarding/{d}/say", params={"ref": r}).json()["say"] for r in q["say_refs"]]
    assert said and all(said)


def test_another_draft_cannot_hear_them(client):
    d, q = _first_question(client)
    other = client.post("/api/onboarding").json()["id"]
    ref = q["say_refs"][0]
    assert client.get(f"/api/onboarding/{other}/say", params={"ref": ref}).status_code == 404
    assert client.get(f"/api/onboarding/{d}/say", params={"ref": f"onb:{other}:q1:1"}).status_code == 404
    assert client.get(f"/api/onboarding/{d}/say", params={"ref": "turn:x:1"}).status_code == 404  # only onb refs


def test_the_answer_result_is_spoken_by_reference(client):
    d, q = _first_question(client)
    r = client.post(f"/api/onboarding/{d}/check/answer",
                    json={"item_id": q["question"]["item_id"], "dont_know": True, "seconds": 3}).json()
    say = client.get(f"/api/onboarding/{d}/say", params={"ref": r["say_refs"][0]}).json()["say"]
    assert "Noted" in say


def test_a_question_reads_up_to_four_options_and_names_the_rest():
    four = onboarding.question_say("Which is fastest?", None, ["O(n)", "O(log n)", "O(1)", "O(n^2)"])
    assert "A: O(n)." in four and "D: O(n^2)." in four
    six = onboarding.question_say("Pick one", None, list("abcdef"))
    assert "6 options, on screen" in six and "A:" not in six


def test_finish_never_reuses_an_id_the_engine_already_has(client):
    from prototype.api import onboarding as o

    n = o._next_id()
    assert o._next_id({n}) != n and o._next_id({n}) > n
