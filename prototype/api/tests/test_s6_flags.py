"""S6: a flagged generated question is held out of the evidence until an admin clears it.

The twin tests run at World level, where submit_block lets us choose which answers are right without keys."""

from __future__ import annotations

import pytest

from prototype.api import db, flags, kg_read
from prototype.api.engine import world

SID = "S028"
PATTERN = "WRRWRRRWRRRRRRR"  # W = a miss; 3 misses among 15 answers


def _questions(source: str, n: int) -> list[str]:
    kg_read.preload() if kg_read._ROWS is None else None
    return sorted(q for q, r in kg_read._ROWS.items() if r["source"] == source)[:n]


def _topic(w) -> str:
    return w.latest(SID)[1]["week"]["blocks"][0]["micro"]


def _answer(w, topic: str, qids: list[str], pattern: str) -> None:
    graded = [{"item": {"id": f"quiz_{q}__{topic}", "activity": "quiz_item", "minutes": 5}, "correct": c == "R",
               "attempts": 1, "minutes": 1.0} for q, c in zip(qids, pattern)]
    w.submit_block(SID, topic, graded)


def _state(w, topic: str) -> dict:
    return w.store.states(SID)[topic].model_dump()


@pytest.fixture()
def fresh(client):
    client.post("/api/admin/reset")
    with db.cursor() as cur:  # World-level tests run in this thread: never on the dev database
        assert cur.connection.info.dbname.startswith("funda_test"), cur.connection.info.dbname
    w = world()
    return w, _topic(w), _questions("derived", len(PATTERN))


def test_the_pool_has_generated_and_past_paper_questions(client):
    assert len(_questions("derived", 15)) == 15 and _questions("pyq", 3)


def test_flagging_every_miss_never_ends_with_more_mastery(fresh):
    w, topic, qids = fresh
    _answer(w, topic, qids, PATTERN)
    plain = _state(w, topic)

    client_reset = w.reset
    client_reset()
    _answer(w, topic, qids, PATTERN)
    wrong = [q for q, c in zip(qids, PATTERN) if c == "W"]
    for q in wrong:
        out = flags.flag(SID, q, "wrong_answer", None)
        assert out["held"]
    assert flags.held_questions(SID) == set(wrong)  # at least one flag was held
    flagged = _state(w, topic)

    print(f"S6 twins: checks {plain['assessments_taken']} vs {flagged['assessments_taken']}; "
          f"proven {plain['proficiency_demonstrated']} vs {flagged['proficiency_demonstrated']}; "
          f"mean {plain['predicted_mean']:.3f} vs {flagged['predicted_mean']:.3f}")
    assert flagged["assessments_taken"] == plain["assessments_taken"] - len(wrong)  # held answers aren't checks
    assert flagged["proficiency_demonstrated"] <= plain["proficiency_demonstrated"]  # mastery = Proven
    assert len(flagged["passed_items"]) == len(plain["passed_items"])  # the right answers all stay


def test_flagging_a_miss_cannot_earn_proof(fresh):
    """Search for a pattern where plain removal would prove the topic and the full log would not: the guard holds."""
    w, topic, qids = fresh
    for pattern in ("WRRWRRRWRRRRRRR", "WWRRRRRRRRRR", "RWRWRRRRRRRR", "WRRRWRRRRRRR"):
        w.reset()
        _answer(w, topic, qids, pattern)
        plain = _state(w, topic)["proficiency_demonstrated"]
        for q, c in zip(qids, pattern):
            if c == "W":
                flags.flag(SID, q, "wrong_answer", None)
        assert _state(w, topic)["proficiency_demonstrated"] <= plain, pattern


def test_the_log_replays_to_the_same_state_and_clearing_equals_never_flagged(fresh):
    w, topic, qids = fresh
    _answer(w, topic, qids, PATTERN)
    never = w.store.states(SID)

    for q, c in zip(qids, PATTERN):
        if c == "W":
            flags.flag(SID, q, "wrong_answer", None)
    live = w.store.states(SID)
    assert {t: s.model_dump() for t, s in w.store.replay(SID).items()} == {t: s.model_dump() for t, s in live.items()}
    assert live[topic].model_dump() != never[topic].model_dump()  # the hold changed something

    for q, c in zip(qids, PATTERN):
        if c == "W":
            assert flags.clear(q) == [SID]
    assert not flags.held_questions(SID)
    assert {t: s.model_dump() for t, s in w.store.states(SID).items()} == {t: s.model_dump() for t, s in never.items()}


def test_a_question_flagged_before_it_is_answered_is_held_too(fresh):
    w, topic, qids = fresh
    before = _state(w, topic)
    for q in qids[:4]:
        flags.flag(SID, q, "wrong_answer", None)
    _answer(w, topic, qids[:4], "RRRR")  # right answers on held questions
    assert _state(w, topic)["assessments_taken"] == before["assessments_taken"]
    _answer(w, topic, qids[4:6], "RR")  # an unflagged answer still counts
    assert _state(w, topic)["assessments_taken"] == before["assessments_taken"] + 2


def test_a_flag_on_a_past_paper_question_holds_nothing(fresh):
    w, topic, _ = fresh
    pyq = _questions("pyq", 3)
    _answer(w, topic, pyq, "RRW")
    before = _state(w, topic)
    for q in pyq:
        out = flags.flag(SID, q, "wrong_answer", None)
        assert out["held"] is False
    assert not flags.held_questions(SID)
    assert _state(w, topic) == before
    listed = {r["question_id"]: r["status"] for r in flags.review_list()["flags"]}
    assert all(listed[q] == "review_only" for q in pyq)


def test_the_routes(client):
    client.post("/api/admin/reset")
    q = _questions("derived", 1)[0]
    r = client.post(f"/api/items/{q}/flag", json={"student_id": SID, "reason": "wrong_answer"}).json()
    assert r["held"] and "won't count" in r["message"]
    listed = client.get("/api/admin/flags").json()
    assert listed["held"] == 1 and listed["flags"][0]["status"] == "held"
    assert client.post(f"/api/admin/flags/{q}/clear").json()["cleared_for"] == [SID]
    assert client.get("/api/admin/flags").json()["flags"][0]["status"] == "cleared"
    assert client.post("/api/items/no_such_question/flag", json={"reason": "other"}).status_code == 404
    # the admin page's list of flags still works
    assert any(f["question_id"] == q for f in client.get("/api/admin/status").json()["flags"])
