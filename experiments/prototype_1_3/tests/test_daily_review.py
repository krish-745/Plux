"""T137: the daily review queue from the fixed ladder, weak-to-checked capture, a log row per review, replay."""

import pytest

from experiments.prototype_1_3 import daily_review as dr
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.demo import ev, fresh

TOPIC = "micro_arrays"
OTHER = "micro_sets_logic"
SID = "riya"


@pytest.fixture(autouse=True)
def _d017():
    settings.use("d017")
    yield
    settings.use("baseline")


def _ev(topic, score, t, item="rev"):
    return ev(SID, topic, score, t, signal="active_exercise").model_copy(update={"item_id": f"{topic}:{item}"})


def _prove(store, topic, start=0.0):
    t = start
    for n in range(60):
        store.append_event(_ev(topic, 100, t, item=f"q{n % 3}"))
        t += 0.01
        if store.state(SID, topic).proficiency_demonstrated:
            return t
    raise AssertionError("never proven")


def _store():
    return fresh("ra4kt").store


def test_queue_comes_only_from_the_ladder_in_a_fixed_order():
    st = _store()
    _prove(st, OTHER, start=0.5)
    _prove(st, TOPIC)
    due = {k: v.next_review_day for k, v in st.states(SID).items() if v.next_review_day is not None}
    assert set(due) == {TOPIC, OTHER}
    assert dr.review_queue(st, SID, 0.5) == []  # nothing is due before its ladder day
    day = max(due.values())
    q = dr.review_queue(st, SID, day)
    assert [i.topic for i in q] == sorted(due, key=lambda k: (due[k], k))
    assert all(i.due_day <= day for i in q)
    assert q == dr.review_queue(st, SID, day)
    first = min(due, key=lambda k: (due[k], k))
    assert [i.topic for i in dr.review_queue(st, SID, min(due.values()))] == [first]


def test_a_review_writes_one_row_with_the_memory_model_fields():
    st = _store()
    _prove(st, TOPIC)
    due = st.state(SID, TOPIC).next_review_day
    st.append_event(_ev(TOPIC, 100, due + 2))
    rows = dr.review_log(st, SID)
    assert len(rows) == 1
    r = rows[0]
    assert (r.student_id, r.topic, r.day, r.outcome) == (SID, TOPIC, due + 2, "pass")
    assert (r.step_before, r.step_after) == (0, 1)
    assert r.elapsed_days == pytest.approx(due + 2 - (due - settings.ACTIVE["review_ladder"][0]))
    assert r.due_day == due and r.event_id > 0


def test_practice_before_the_due_day_is_not_a_review():
    st = _store()
    _prove(st, TOPIC)
    st.append_event(_ev(TOPIC, 100, st.state(SID, TOPIC).next_review_day - 0.5))
    assert dr.review_log(st, SID) == []


def test_proven_then_weak_then_rechecked_is_captured():
    st = _store()
    _prove(st, TOPIC)
    due = st.state(SID, TOPIC).next_review_day
    st.append_event(_ev(TOPIC, 0, due))  # a failed review: proven to weak
    assert not st.state(SID, TOPIC).proficiency_demonstrated
    rows = dr.review_log(st, SID)
    assert [(r.outcome, r.step_after) for r in rows] == [("fail", 0)]
    cap = dr.weak_to_checked(st, SID)
    assert len(cap) == 1 and cap[0].topic == TOPIC and cap[0].weak_day == due and cap[0].checked_day is None
    _prove(st, TOPIC, start=due + 1)
    cap = dr.weak_to_checked(st, SID)
    assert len(cap) == 1 and cap[0].checked_day is not None and cap[0].checked_day > due


def test_replay_reproduces_queue_states_and_log():
    st = _store()
    _prove(st, TOPIC)
    _prove(st, OTHER)
    d = st.state(SID, TOPIC).next_review_day
    st.append_event(_ev(TOPIC, 100, d))
    st.append_event(_ev(OTHER, 0, st.state(SID, OTHER).next_review_day))

    def snap():
        return (
            dr.review_queue(st, SID, 40.0),
            {k: v.model_dump_json() for k, v in st.states(SID).items()},
            dr.review_log(st, SID),
            dr.weak_to_checked(st, SID),
        )

    before = snap()
    assert before[2] and before[3]
    st.replay(SID)
    assert snap() == before
    st.replay(SID)
    assert snap() == before
