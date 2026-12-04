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


# ---- Part B: the practice-vs-exam gap ----

from experiments.prototype_1_3.schemas import EvidenceEvent  # noqa: E402
from prototype.api import practice_gap  # noqa: E402


def _ev(kind, right, skill="t1", n=[0]):
    n[0] += 1
    return EvidenceEvent(event_id=n[0], student_id=SID, node_id=skill, item_id=f"q{n[0]}", signal_type=kind,
                         raw_score=100.0 if right else 0.0)


def _run(practice_right, practice_total, exam_right, exam_total):
    evs = [_ev("diagnostic_quiz", i < practice_right) for i in range(practice_total)]
    evs += [_ev("final_exam", i < exam_right) for i in range(exam_total)]
    return practice_gap.practice_exam_gap(evs)


def test_gap_found_at_the_thresholds():
    # practice 4/5 = 0.80, exam 2/5 = 0.40: both exactly at the line
    g = _run(4, 5, 2, 5)
    assert g == [{"skill": "t1", "practice_acc": 0.8, "practice_n": 5, "exam_acc": 0.4, "exam_n": 5}]


def test_no_gap_below_the_thresholds():
    assert _run(3, 5, 0, 5) == []   # practice 0.60 is under 0.80
    assert _run(4, 4, 0, 5) == []   # only 4 practice answers
    assert _run(4, 5, 3, 5) == []   # exam 0.60 is over 0.40
    assert practice_gap.practice_exam_gap([]) == []


def test_gap_needs_three_exam_answers():
    assert _run(5, 5, 0, 2) == []  # 2 wrong exam answers: no gap
    assert len(_run(5, 5, 1, 3)) == 1  # 3 answers, 1/3 = 0.33: a gap


def test_gap_disappears_when_exam_accuracy_recovers():
    evs = [_ev("active_exercise", True) for _ in range(6)] + [_ev("final_exam", False) for _ in range(5)]
    assert len(practice_gap.practice_exam_gap(evs)) == 1
    evs += [_ev("final_exam", True) for _ in range(5)]  # only the latest 5 exam answers count
    assert practice_gap.practice_exam_gap(evs) == []


def test_board_taps_do_not_count_as_practice():
    evs = [_ev("board_practice", True) for _ in range(9)] + [_ev("final_exam", False) for _ in range(3)]
    assert practice_gap.practice_exam_gap(evs) == []


def test_gaps_route_and_plan_data(client):
    r = client.get(f"/api/students/{SID}/gaps")
    assert r.status_code == 200 and isinstance(r.json()["gaps"], list)
    from prototype.api import context
    assert "gaps" in context.plan_of(world(), SID)
