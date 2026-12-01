from datetime import UTC, datetime, timedelta

from prototype.api.engine2 import evidence, store
from prototype.api.engine2.engine import Engine, replay

from .conftest import isolated_db


def answer_events(conn):
    questions = conn.execute(
        """SELECT e.src FROM kg_edges e JOIN kg_answers a ON a.question_id = e.src
           WHERE e.type = 'tests' GROUP BY e.src ORDER BY count(*) DESC, e.src LIMIT 3"""
    ).fetchall()
    assert len(questions) == 3
    at = datetime(2026, 1, 1, tzinfo=UTC)
    return [evidence.AnswerEvent(f"test-{i}", "test-student", q, i % 3 != 1, at + timedelta(days=i))
            for i, (q,) in enumerate(questions)]


def test_same_events_same_states_twice(shadow_db):
    events = answer_events(shadow_db)
    with isolated_db() as other:
        first, second = Engine(shadow_db), Engine(other)
        for event in events:
            assert first.on_event(event) == second.on_event(event)
        assert store.load_states(shadow_db, events[0].student_id) == store.load_states(other, events[0].student_id)


def test_replay_equals_live(shadow_db):
    engine = Engine(shadow_db)
    events = answer_events(shadow_db)
    for event in events:
        engine.on_event(event)
        assert engine.on_event(event) == []
    live = store.load_states(shadow_db, events[0].student_id)
    assert live
    assert replay(shadow_db, events[0].student_id) == live
