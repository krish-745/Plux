"""start_check (04c tool 3) and 04e §7's question picker: a check session, its questions, its answers."""

from __future__ import annotations

import pytest

from prototype.api import checks, db, kg_read
from prototype.api.engine import world

SID = "S026"


def _topic(w) -> str:
    """A week topic with enough gradable questions for a 3-question check."""
    for b in w.latest(SID)[1]["week"]["blocks"]:
        pool = [c for c in checks.candidates(w, SID, b["micro"]) if kg_read.key_for(c["question_id"])]
        if len(pool) >= 4:
            return b["micro"]
    pytest.skip("no week topic with four gradable questions")


@pytest.fixture()
def fresh(client):
    client.post("/api/admin/reset")
    with db.cursor() as cur:
        assert cur.connection.info.dbname.startswith("funda_test"), cur.connection.info.dbname
    w = world()
    return w, _topic(w)


def test_a_test_out_is_three_fresh_gradable_questions(fresh, client):
    w, topic = fresh
    out = checks.start_check(w, SID, "test_out", topic)
    assert out["n_items"] == 3 and out["unit"] == topic, out
    page = client.get(f"/api/students/{SID}/checks/{out['check_id']}").json()
    qs = page["questions"]
    assert len(qs) == 3 and len({q["question_id"] for q in qs}) == 3
    assert all("answer" not in q and "solution" not in q for q in qs)  # never the key


def test_the_pick_is_closest_to_the_target_chance(fresh):
    w, topic = fresh
    items, why = checks.pick(w, SID, topic, "placement", n=2)
    assert why is None
    rest, _ = checks.pick(w, SID, topic, "placement", n=50)
    t = checks.target("placement", 0.25)
    worst_chosen = max(abs(i["p"] - t) for i in items)
    assert all(abs(r["p"] - t) >= worst_chosen - 0.25 for r in rest[len(items):])  # ordered by distance (c differs)
    assert [i["item_id"] for i in items] == [r["item_id"] for r in rest[:2]]  # same order, same ties every time


def test_answers_become_evidence_once(fresh, client):
    w, topic = fresh
    out = checks.start_check(w, SID, "prove_it", topic)
    before = w.store.states(SID)[topic].assessments_taken
    page = client.get(f"/api/students/{SID}/checks/{out['check_id']}").json()
    body = {"answers": [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0]}
                        for q in page["questions"]]}
    r = client.post(f"/api/students/{SID}/checks/{out['check_id']}/answers", json=body)
    assert r.status_code == 200 and r.json()["recorded"] == out["n_items"]
    assert w.store.states(SID)[topic].assessments_taken == before + out["n_items"]
    again = client.post(f"/api/students/{SID}/checks/{out['check_id']}/answers", json=body)
    assert again.status_code == 409


def test_answered_questions_are_not_asked_again_within_14_days(fresh, client):
    w, topic = fresh
    first = checks.start_check(w, SID, "placement", topic)
    page = client.get(f"/api/students/{SID}/checks/{first['check_id']}").json()
    asked = {q["question_id"] for q in page["questions"]}
    client.post(f"/api/students/{SID}/checks/{first['check_id']}/answers",
                json={"answers": [{"item_id": q["item_id"], "response": 0} for q in page["questions"]]})
    items, _ = checks.pick(w, SID, topic, "placement", n=50)
    assert not asked & {i["question_id"] for i in items}


def test_none_says_why(fresh):
    w, topic = fresh
    assert checks.start_check(w, SID, "quiz", topic)["none"] == "unsupported"
    assert checks.start_check(w, SID, "test_out", "no_such_topic")["none"] == "not_found"
    w.store.now_days = None
    items, why = checks.pick(w, SID, topic, "review", n=999)
    assert why is None and items  # nothing proven yet: every question is a review candidate


def test_the_tool_schema_is_the_contract():
    assert checks.TOOL["name"] == "start_check"
    assert checks.TOOL["parameters"]["properties"]["kind"]["enum"] == ["placement", "prove_it", "review", "test_out"]
