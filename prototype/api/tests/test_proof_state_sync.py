"""Proof-3: stored topic states are replayed once when the active proof preset differs from the one they were
computed under. The record is a one-row table in the engine store, so it works on SQLite and Postgres alike."""

import pytest

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent
from prototype.api import engine


@pytest.fixture(autouse=True)
def _restore():
    yield
    settings.use("baseline")


def _world(preset):
    seed, students = mock_seed()
    st = Store(KnowledgeGraph(seed), Calibration())
    st.reset_all(students)
    sid = students[0]["student_id"]
    return st, Buddy(st), sid


def _answer(st, sid, topic, n=6):
    for i in range(n):
        st.append_event(EvidenceEvent(
            event_id=0, student_id=sid, node_id=topic, item_id=f"q{i}__{topic}", signal_type="diagnostic_quiz",
            raw_score=100.0, timestamp_days=float(i + 1)))


def _dump(st, sid):
    return {k: v.model_dump() for k, v in st.states(sid).items()}


def _stored_under_d017():
    settings.use("d017")
    st, buddy, sid = _world("d017")
    topic = sorted(st.kg.micro)[0]
    buddy.initial_plan(sid)
    _answer(st, sid, topic)
    st.set_proof_preset("d017")
    return st, buddy, sid


def test_restart_under_confident_equals_a_fresh_replay_then_stays_quiet(monkeypatch):
    st, buddy, sid = _stored_under_d017()
    old = _dump(st, sid)
    v0 = st.latest_plan(sid)[0]

    settings.use("confident")
    assert engine.sync_proof_states(st, buddy, "confident") == [sid]
    new = _dump(st, sid)
    assert new != old  # the uncertainty was only tracked, never used, under d017: elo_var moved

    expect_store, _, _ = _world("confident")
    expect_store.db.execute("DELETE FROM students")
    expect_store.add_student(st.profile(sid))
    for e in st.events(sid):
        expect_store.db.execute("INSERT INTO evidence_log VALUES (?, ?, ?)", (e.event_id, sid, e.model_dump_json()))
    assert new == {k: v.model_dump() for k, v in expect_store.replay(sid).items()}

    assert st.proof_preset() == "confident"
    assert st.latest_plan(sid)[0] == v0 + 1  # re-planned once, with the rule named

    monkeypatch.setattr(st, "replay", lambda *_: pytest.fail("a second restart must not replay"))
    assert engine.sync_proof_states(st, buddy, "confident") == []
    assert st.latest_plan(sid)[0] == v0 + 1


def test_switching_back_to_d017_replays_again():
    st, buddy, sid = _stored_under_d017()
    settings.use("confident")
    engine.sync_proof_states(st, buddy, "confident")
    settings.use("d017")
    assert engine.sync_proof_states(st, buddy, "d017") == [sid]
    assert st.proof_preset() == "d017"


def test_a_reset_forgets_the_record():
    st, _, sid = _stored_under_d017()
    assert st.proof_preset() == "d017"
    st.reset_all(mock_seed()[1])
    assert st.proof_preset() is None
