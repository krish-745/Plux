"""Proof-3 FP-3 and FP-4: the score's uncertainty (elo_var) is stored with the topic state and a reset reloads it."""

from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api.engine import world

SID = "S026"


def _snapshot(w):
    return {k: s.model_dump() for k, s in w.store.states(SID).items()}


def test_reset_reloads_elo_var_with_the_rest(client):
    w = world()
    client.post("/api/admin/reset")
    fresh = _snapshot(w)
    topic = next(t for t, s in w.store.states(SID).items() if s.assessments_taken == 0)
    for i in range(3):
        w.store.append_event(EvidenceEvent(
            event_id=0, student_id=SID, node_id=topic, item_id=f"reset-q{i}", signal_type="diagnostic_quiz",
            raw_score=100, timestamp_days=float(i + 1),
        ))
    moved = w.store.states(SID)[topic]
    assert moved.elo_var < fresh[topic]["elo_var"]  # the answers made us surer, and it was saved
    client.post("/api/admin/reset")
    assert _snapshot(world()) == fresh


def test_postgres_store_replays_once_when_the_preset_changes(client):
    """The PG twin of test_proof_state_sync: the record lives in the engine schema and a reset sets it."""
    w = world()
    client.post("/api/admin/reset")
    assert w.store.proof_preset() == w.preset
    assert w._upgrade_proof_states() == []
    w.store.set_proof_preset("d017" if w.preset != "d017" else "confident")
    w._upgrade_proof_states()
    assert w.store.proof_preset() == w.preset
    assert w._upgrade_proof_states() == []
