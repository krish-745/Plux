"""X5: Board taps are a light practice signal; the practice-vs-exam gap check."""

from experiments.prototype_1_3 import normalizer
from prototype.api.engine import world

SID = "S026"


def _fresh_topic(client):
    w = world()
    client.post("/api/admin/reset")
    topic = next(t for t, s in w.store.states(SID).items() if s.assessments_taken == 0)
    return w, topic


def test_board_practice_is_the_lightest_signal():
    assert normalizer.BASE_WEIGHTS["board_practice"] == min(normalizer.BASE_WEIGHTS.values())


def test_correct_tap_raises_the_score_a_little(client):
    w, topic = _fresh_topic(client)
    before = w.store.states(SID)[topic]
    r = client.post(f"/api/students/{SID}/board-tap", json={"skill": topic, "item": "board-1", "correct": True})
    assert r.status_code == 200 and r.json()["recorded"] is True
    after = w.store.states(SID)[topic]
    assert before.predicted_mean < after.predicted_mean < before.predicted_mean + 0.1
    assert after.proficiency_demonstrated is False
    assert after.assessments_taken == before.assessments_taken and after.passed_items == before.passed_items


def test_many_correct_taps_never_prove_a_skill(client):
    w, topic = _fresh_topic(client)
    for i in range(40):
        client.post(f"/api/students/{SID}/board-tap", json={"skill": topic, "item": f"board-{i}", "correct": True})
    s = w.store.states(SID)[topic]
    assert s.proficiency_demonstrated is False
    assert s.passed_items == [] and s.proof_passed_questions == [] and s.run == 0
    # and a replay from the log gives the same state
    assert w.store.replay(SID)[topic].proficiency_demonstrated is False


def test_wrong_tap_changes_nothing(client):
    w, topic = _fresh_topic(client)
    before = w.store.states(SID)[topic].model_dump()
    n = len(w.store.events(SID))
    r = client.post(f"/api/students/{SID}/board-tap", json={"skill": topic, "item": "board-x", "correct": False})
    assert r.json() == {"recorded": False}
    assert w.store.states(SID)[topic].model_dump() == before
    assert len(w.store.events(SID)) == n


def test_tap_on_unknown_skill_is_404(client):
    r = client.post(f"/api/students/{SID}/board-tap", json={"skill": "no-such", "item": "i", "correct": True})
    assert r.status_code == 404
