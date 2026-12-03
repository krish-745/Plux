"""Proof-3: stored topic states are replayed once when the active proof preset differs from the one they were
computed under. The record is a one-row table in the engine store, so it works on SQLite and Postgres alike."""

import pytest

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, EvidenceEvent
from prototype.api import engine


@pytest.fixture(autouse=True)
def _restore():
    active = settings.ACTIVE.copy()
    yield
    settings.ACTIVE.clear()
    settings.ACTIVE.update(active)


def _world(preset):
    seed, students = mock_seed()
    st = Store(KnowledgeGraph(seed), Calibration())
    st.reset_all(students)
    sid = students[0]["student_id"]
    return st, Buddy(st), sid


def _answer(st, sid, topic, n=6, *, eligible=None):
    for i in range(n):
        proof = None if eligible is None else AssessmentProof(
            question_id=f"q{i}", trust="person-checked", eligible=eligible, strong=eligible, unseen=True)
        st.append_event(EvidenceEvent(
            event_id=0, student_id=sid, node_id=topic, item_id=f"q{i}__{topic}", signal_type="diagnostic_quiz",
            raw_score=100.0, timestamp_days=float(i + 1), proof=proof))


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


@pytest.mark.parametrize("old_preset", ["d017", "confident:eligible-v1"])
def test_restart_under_confident_equals_a_fresh_replay_then_stays_quiet(monkeypatch, old_preset):
    st, buddy, sid = _stored_under_d017()
    topic = sorted(st.kg.micro)[0]
    st.set_proof_preset(old_preset)
    _answer(st, sid, topic, n=1, eligible=True)
    st.append_event(EvidenceEvent(
        event_id=0, student_id=sid, node_id=topic, item_id="hinted-miss",
        signal_type="diagnostic_quiz", raw_score=0, attempts=2, timestamp_days=7.0))
    old = _dump(st, sid)
    v0 = st.latest_plan(sid)[0]

    settings.use("confident")
    assert engine.sync_proof_states(st, buddy, "confident") == [sid]
    new = _dump(st, sid)
    assert new != old
    assert new[topic]["proof_checks"] == 2
    assert new[topic]["passed_items"] == [f"q0__{topic}"]
    assert new[topic]["proof_timestamp_days"] == 7.0
    assert not new[topic]["proof_latest_pass"]
    assert new[topic]["assessments_taken"] == old[topic]["assessments_taken"]
    assert new[topic]["predicted_mean"] == old[topic]["predicted_mean"]

    expect_store, _, _ = _world("confident")
    expect_store.db.execute("DELETE FROM students")
    expect_store.add_student(st.profile(sid))
    for e in st.events(sid):
        expect_store.db.execute("INSERT INTO evidence_log VALUES (?, ?, ?)", (e.event_id, sid, e.model_dump_json()))
    assert new == {k: v.model_dump() for k, v in expect_store.replay(sid).items()}

    assert st.proof_preset() == "confident:asymmetric-v2"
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


def test_confident_replay_requires_strong_legacy_proof_or_a_confident_eligibility_stamp():
    settings.use("d019")
    st, buddy, sid = _world("d019")
    topic = sorted(st.kg.micro)[0]
    for k, (question, strong) in enumerate((("hinted", False), ("unhinted", True)), 1):
        old_proof = {
            "question_id": question, "trust": "person-checked", "eligible": True, "strong": strong, "unseen": strong,
        }
        st.append_event(EvidenceEvent(
            event_id=0, student_id=sid, node_id=topic, item_id=question, signal_type="diagnostic_quiz",
            raw_score=100.0, timestamp_days=float(k), proof=old_proof))
    assert st.state(sid, topic).proof_checks == 2  # d019 still uses its previous eligibility gate
    st.set_proof_preset("d019")
    settings.use("confident")
    assert engine.sync_proof_states(st, buddy, "confident") == [sid]
    state = st.state(sid, topic)
    assert state.assessments_taken == 2 and state.proof_checks == 1
    assert state.passed_items == ["unhinted"]
    assert state.proof_timestamp_days == 2.0


def test_a_reset_forgets_the_record():
    st, _, sid = _stored_under_d017()
    assert st.proof_preset() == "d017"
    st.reset_all(mock_seed()[1])
    assert st.proof_preset() is None
