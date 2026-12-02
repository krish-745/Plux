"""P1_BELIEF=p2: tech-2's prototype 2 drives mastery, Proven and due through the one seam, `P1Store._apply`
(prototype/api/mastery_p2.py). These run at World level on the test database, like test_s6_flags.py."""

from __future__ import annotations

import pytest

from prototype.api import db, flags, kg_read

SID = "S028"


def _questions(n: int, source: str = "derived") -> list[str]:
    kg_read.preload() if kg_read._ROWS is None else None
    return sorted(q for q, r in kg_read._ROWS.items() if r["source"] == source)[:n]


def _answer(w, topic: str, qids: list[str], pattern: str) -> None:
    graded = [{"item": {"id": f"quiz_{q}__{topic}", "activity": "quiz_item", "minutes": 5}, "correct": c == "R",
               "attempts": 1, "minutes": 1.0} for q, c in zip(qids, pattern)]
    w.submit_block(SID, topic, graded)


def swap_back(w, old) -> None:
    """Put the session's p1 World back. A World installs belief V7 through a context manager; when a dropped World is
    garbage-collected that manager puts the baseline functions back for the whole process (no forgetting at all), so
    the p2 World is closed here, at a known moment, and V7 is installed again for the World that stays."""
    from experiments.prototype_1_3 import kt_variants as V
    from prototype.api import engine, mastery_p2

    w._stack.close()
    old._stack.enter_context(V.installed(V.VARIANTS[engine.BELIEF_VARIANT]))
    engine._world = old
    mastery_p2.reload()


@pytest.fixture()
def p2(client, monkeypatch):
    """A World built with P1_BELIEF=p2; afterwards the session's p1 World comes back."""
    from prototype.api import engine, mastery_p2

    old = engine.world()
    monkeypatch.setenv("P1_BELIEF", "p2")
    engine._world, mastery_p2._bridge = None, None
    with db.cursor() as cur:
        assert cur.connection.info.dbname.startswith("funda_test"), cur.connection.info.dbname
    w = engine.world()
    w.reset()
    assert w.store._belief == "p2"
    topic = w.latest(SID)[1]["week"]["blocks"][0]["micro"]
    yield w, topic
    monkeypatch.undo()
    swap_back(w, old)
    client.post("/api/admin/reset")


def test_an_answer_carries_a_p2_state_and_the_fields_come_from_it(p2):
    w, topic = p2
    _answer(w, topic, _questions(3), "RRW")
    s = w.store.states(SID)[topic]
    assert s.p2 and s.p2["skill_id"] and s.p2["n_answers"] == 3
    assert 0.0 <= s.p_mastery <= 1.0 and 0.0 <= s.lcb_25 <= s.p_mastery
    assert s.predicted_mean <= s.p_mastery + 1e-9  # the bar's number is mastery faded by recall, never above it
    assert s.assessments_taken == 3  # prototype 1's counters still move: the triggers read them


def test_replay_gives_the_same_states_as_the_live_answers(p2):
    w, topic = p2
    _answer(w, topic, _questions(12), "RRWRRRWRRRRR")
    live = {k: v.model_dump() for k, v in w.store.states(SID).items()}
    replayed = {k: v.model_dump() for k, v in w.store.replay(SID).items()}
    assert replayed[topic] == live[topic]
    assert replayed == live


def test_steady_passes_on_unseen_questions_prove_and_a_lucky_pair_does_not(p2):
    w, topic = p2
    qs = _questions(14)
    _answer(w, topic, qs[:2], "RR")
    assert not w.store.states(SID)[topic].proficiency_demonstrated  # two right answers are not proof
    _answer(w, topic, qs[2:], "RRRRRRRRRRRR")
    s = w.store.states(SID)[topic]
    assert s.proficiency_demonstrated and s.p2["status"] == "proven"
    assert s.next_review_day is not None and s.next_review_day > w.clock(SID)


def test_a_proven_topic_falls_due_on_the_planner_clock(p2):
    w, topic = p2
    _answer(w, topic, _questions(14), "R" * 14)
    raw = w.store.states(SID)[topic]
    assert raw.proficiency_demonstrated
    w.set_clock(SID, raw.next_review_day + 1)
    w.store.now_days = raw.next_review_day + 1
    later = w.store.planning_states(SID)[topic]
    assert later.proficiency_demonstrated  # due is still proven, with its review date passed
    assert later.next_review_day <= w.store.now_days
    assert later.lcb_25 < raw.lcb_25  # forgetting widened the uncertainty
    assert later.predicted_mean < raw.predicted_mean  # and the strength bar fades


def test_flagging_a_miss_cannot_earn_proof_under_p2(p2):
    w, topic = p2
    qs = _questions(15)
    pattern = "WRRWRRRWRRRRRRR"
    _answer(w, topic, qs, pattern)
    plain = w.store.states(SID)[topic].proficiency_demonstrated
    for q, c in zip(qs, pattern):
        if c == "W":
            flags.flag(SID, q, "wrong_answer", None)
    after = w.store.states(SID)[topic]
    assert after.proficiency_demonstrated <= plain
    if not plain:
        assert not after.proficiency_demonstrated and (not after.p2 or after.p2["status"] != "proven")
    w.store.now_days = w.clock(SID)
    assert w.store.planning_states(SID)[topic].proficiency_demonstrated == after.proficiency_demonstrated


@pytest.mark.skipif(__import__("os").environ.get("P1_BELIEF", "p2") != "p1", reason="only when the suite runs on the old engine")
def test_the_p1_world_is_untouched_when_the_flag_is_off(client):
    from prototype.api import engine

    w = engine.world()
    assert w.store._belief == "p1"
    topic = w.latest(SID)[1]["week"]["blocks"][0]["micro"]
    _answer(w, topic, _questions(2), "RR")
    assert w.store.states(SID)[topic].p2 is None


def test_a_due_review_that_does_not_hold_is_back_from_review_in_the_progress(p2, client):
    w, topic = p2
    _answer(w, topic, _questions(14), "R" * 14)
    raw = w.store.states(SID)[topic]
    assert raw.proficiency_demonstrated and not raw.back_from_review
    w.set_clock(SID, raw.next_review_day + 1)
    _answer(w, topic, _questions(16)[14:], "W")
    s = w.store.states(SID)[topic]
    assert not s.proficiency_demonstrated and s.back_from_review
    row = next(x for x in client.get(f"/api/students/{SID}/model").json()["topics"] if x["topic"] == topic)
    assert row["progress"]["back_from_review"] is True
