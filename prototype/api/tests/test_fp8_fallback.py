"""FP-8: restart an existing confident store using the d017 default."""

import pytest

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import AssessmentProof, EvidenceEvent
from experiments.prototype_1_3.stats import sigmoid
from prototype.api import engine


def test_fp8_fallback_replays_existing_states_once_and_serves_d017_proof(client, monkeypatch):
    monkeypatch.delenv("P1_PRESET", raising=False)
    w = engine.world()
    sid, topic = "S026", "memory_hierarchy"
    client.post("/api/admin/reset").raise_for_status()
    active = settings.ACTIVE.copy()
    restarted = None
    try:
        settings.use("confident")
        for day in range(1, 4):
            item = f"fp8-clean-{day}"
            w.store.append_event(EvidenceEvent(
                event_id=0, student_id=sid, node_id=topic, item_id=item, signal_type="diagnostic_quiz",
                raw_score=100.0, timestamp_days=day / 100,
                proof=AssessmentProof(question_id=item, trust="person-checked", eligible=True,
                                      strong=True, unseen=True, confident_eligible=True),
            ))
        w.store.set_proof_preset(engine._proof_preset_record("confident"))
        before = w.store.state(sid, topic)
        assert before.elo_var < settings.CONF_PRIOR_VAR
        version = w.latest(sid)[0]

        restarted = engine.World()
        with monkeypatch.context() as context:
            context.setattr(engine, "_world", restarted)
            after = restarted.store.state(sid, topic)
            assert after.assessments_taken == before.assessments_taken == 3
            assert after.passed_items == before.passed_items
            assert after.elo_theta != before.elo_theta and after.elo_var == settings.CONF_PRIOR_VAR
            assert restarted.store.proof_preset() == "d017"
            assert restarted.latest(sid)[0] == version + 1
            context.setattr(restarted.store, "replay", lambda *_: pytest.fail("second restart replayed"))
            assert restarted._upgrade_proof_states() == []

            status = client.get("/api/admin/status").raise_for_status().json()
            assert status["engine"] == {"preset": "d017", "proof_rule": "bar_elo"}
            model = client.get(f"/api/students/{sid}/model").raise_for_status().json()
            row = next(row for row in model["topics"] if row["topic"] == topic)
            assert row["state"] == "practising"
            assert row["progress"]["ability"] == round(sigmoid(after.elo_theta), 3)
            assert row["progress"]["ability_needed"] == settings.ELO_PROVEN
            assert "evidence" not in row["progress"]
    finally:
        if restarted is not None:
            restarted._stack.close()
        settings.ACTIVE.clear()
        settings.ACTIVE.update(active)
        client.post("/api/admin/reset").raise_for_status()
