"""Proof-3 FP-3 and FP-4: the score's uncertainty (elo_var) is stored with the topic state and a reset reloads it."""

from experiments.prototype_1_3.schemas import EvidenceEvent
from experiments.prototype_1_3 import settings
from prototype.api.engine import _proof_preset_record, world

SID = "S026"


def _snapshot(w):
    return {k: s.model_dump() for k, s in w.store.states(SID).items()}


def test_reset_reloads_elo_var_with_the_rest(client, monkeypatch):
    w = world()
    monkeypatch.setattr(w, "preset", "confident")
    active = settings.ACTIVE.copy()
    settings.use("confident")
    try:
        client.post("/api/admin/reset").raise_for_status()
        fresh = _snapshot(w)
        topic = next(t for t, s in w.store.states(SID).items() if s.assessments_taken == 0)
        for i in range(3):
            w.store.append_event(EvidenceEvent(
                event_id=0, student_id=SID, node_id=topic, item_id=f"reset-q{i}", signal_type="diagnostic_quiz",
                raw_score=100, timestamp_days=float(i + 1), proof={
                    "question_id": f"reset-q{i}", "trust": "person-checked",
                    "eligible": True, "strong": True, "unseen": True,
                },
            ))
        moved = w.store.states(SID)[topic]
        assert moved.elo_var < fresh[topic]["elo_var"]
        assert moved.proof_timestamp_days == 3.0
        client.post("/api/admin/reset").raise_for_status()
        assert _snapshot(world()) == fresh
    finally:
        settings.ACTIVE.clear()
        settings.ACTIVE.update(active)


def test_postgres_store_replays_once_when_the_preset_changes(client):
    """The PG twin of test_proof_state_sync: the record lives in the engine schema and a reset sets it."""
    w = world()
    client.post("/api/admin/reset")
    assert w.store.proof_preset() == _proof_preset_record(w.preset)
    assert w._upgrade_proof_states() == []
    w.store.set_proof_preset("d017" if w.preset != "d017" else "confident")
    w._upgrade_proof_states()
    assert w.store.proof_preset() == _proof_preset_record(w.preset)
    assert w._upgrade_proof_states() == []
