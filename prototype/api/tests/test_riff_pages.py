"""The Plan v1 and Today v2 riff read models: shape, determinism, unknown students, and the pack open rule."""

import pytest

from prototype.api import db, riff_pages
from prototype.api.engine import world

SID = "S028"
URL = f"/api/students/{SID}"


@pytest.fixture(autouse=True)
def _clean(client):
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_pack_opens")
    yield
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_pack_opens")


def test_plan_days_is_seven_days_and_repeatable(client):
    a = client.get(f"{URL}/plan/days")
    assert a.status_code == 200, a.text
    body = a.json()
    assert len(body["days"]) == 7
    assert sum(1 for d in body["days"] if d["d"] == "Today") == 1
    placed = sum(s["m"] for d in body["days"] for s in d["sessions"])
    assert placed == body["minutes"] <= body["planned_minutes"]  # minutes are the ones on the days, not the whole kept week
    for d in body["days"]:
        for s in d["sessions"]:
            assert s["kind"] in ("review", "practice", "new", "revision") and s["m"] > 0
    assert client.get(f"{URL}/plan/days").json() == body  # deterministic
    assert client.get("/api/students/NOPE/plan/days").status_code == 404


def test_degree_lists_terms_in_order(client):
    r = client.get(f"{URL}/plan/degree")
    assert r.status_code == 200, r.text
    body = r.json()
    nums = [t["term"] for t in body["terms"]]
    assert nums == sorted(nums) and nums
    assert {t["state"] for t in body["terms"]} <= {"done", "now", "ahead"}
    assert all(t["state"] == "done" for t in body["terms"] if t["term"] < body["current_semester"])


def test_goals_overview_puts_the_students_goal_first(client):
    body = client.get(f"{URL}/goals/overview").json()
    assert body["goals"][0]["id"] == body["goal_id"] and body["goals"][0]["lead"]
    assert all(g["proven"] <= g["of"] for g in body["goals"])


def test_packs_charge_and_open_only_when_ready(client):
    body = client.get(f"{URL}/packs").json()
    assert [p["tier"] for p in body["packs"]] == ["bronze", "silver", "gold"]
    assert all(p["have"] <= p["need"] for p in body["packs"])
    assert client.post(f"{URL}/packs/platinum/open").status_code == 404
    w = world()
    days = {int(d) for d in range(0, 3)}
    orig = riff_pages.proof_days
    riff_pages.proof_days = lambda *_: days
    try:
        w.set_clock(SID, 2)
        ready = {p["tier"]: p["ready"] for p in client.get(f"{URL}/packs").json()["packs"]}
        assert ready["bronze"] and not ready["gold"]
        assert client.post(f"{URL}/packs/gold/open").status_code == 409
        assert client.post(f"{URL}/packs/bronze/open").status_code == 200
        after = {p["tier"]: p for p in client.get(f"{URL}/packs").json()["packs"]}
        assert not after["bronze"]["ready"] and after["bronze"]["have"] == 0
    finally:
        riff_pages.proof_days = orig
        w.set_clock(SID, 0)


def test_deck_follows_the_challenge_flag_and_reveals_after_an_answer(client, monkeypatch):
    monkeypatch.delenv("P1_DAILY_CHALLENGE", raising=False)
    off = client.get(f"{URL}/deck")
    assert off.status_code == 403 and off.json()["detail"]["reason"] == "disabled"
    monkeypatch.setenv("P1_DAILY_CHALLENGE", "1")
    try:
        deck = client.get(f"{URL}/deck")
        assert deck.status_code == 200, deck.text
        body = deck.json()
        assert all(c["topic_name"] for c in body["cards"])
        mcq = next((c for c in body["cards"] if c["format"] == "mcq"), None)
        if mcq is not None:
            sent = client.post(f"{URL}/deck/answer", json={"question_id": mcq["question_id"], "day": body["day"], "response": 0})
            assert sent.status_code == 200, sent.text
            assert "answer" in sent.json()["reveal"] and "correct" in sent.json()["result"]
            assert sent.json()["reveal"]["correct_index"] in range(len(mcq["options"]))
        assert client.post(f"{URL}/deck/answer", json={"question_id": "nope", "day": body["day"], "response": 0}).status_code in (409, 422)
    finally:
        with db.cursor() as cur:
            cur.execute("TRUNCATE p1_challenge_days")
