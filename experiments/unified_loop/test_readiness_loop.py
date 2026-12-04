from datetime import timedelta

import pytest

from experiments.unified_loop.readiness_loop import (
    MAX_ABILITY_VARIANCE, MIN_CLEAN_CALIBRATED, MIN_FRESH_CALIBRATED, RELEASE_DAY,
    ReadinessLoop, ready_for_irt,
)
from experiments.unified_loop.test_pipeline import START, answer, integration, setup_loop


def test_handoff_requires_evidence_precision_and_fresh_supply():
    calibrated = {str(i): 0.0 for i in range(8)}
    clean = {str(i) for i in range(MIN_CLEAN_CALIBRATED)}
    available = [str(i + 4) for i in range(MIN_FRESH_CALIBRATED)]
    assert ready_for_irt(available, clean, MAX_ABILITY_VARIANCE, calibrated)
    assert not ready_for_irt(available[:-1], clean, MAX_ABILITY_VARIANCE, calibrated)
    assert not ready_for_irt(available, clean - {"0"}, MAX_ABILITY_VARIANCE, calibrated)
    assert not ready_for_irt(available, clean, MAX_ABILITY_VARIANCE + 0.01, calibrated)
    assert not ready_for_irt(available, clean, MAX_ABILITY_VARIANCE, {})


def test_cold_lkt_and_version_replay_preserve_proof_memory_and_idempotence(integration):
    base = setup_loop(integration)
    snapshot = {q: 1.3 for q in base.graph.items}
    neutral = (-1.0, 1.0, 0.0, 0.0, 0.0, 0.0)
    calibrated = (0.0, 1.0, 0.0, 0.0, 0.0, 0.0)
    loop = ReadinessLoop(base.graph, base.expected, {q for q in snapshot if q != "unsafe"}, integration, "student",
                         START, snapshot=snapshot, fitted={"neutral": neutral, "calibrated": calibrated})
    loop.enter([{"course_id": "course"}])
    offered = loop.recommend(START, 60)
    assert offered.predicted_success == pytest.approx(1.0 / (1.0 + 2.718281828459045))
    assert not loop.calibrated
    assert loop._item_parameters(offered.question_id).b == 0.0

    closed = START + timedelta(seconds=30)
    receipt = answer("clean", offered, closed)
    row = loop.record("cold", offered, closed, [receipt])
    skill = offered.skill_id
    memory = loop.states[skill].memory
    proof = loop.proof_states[skill]
    at = START + timedelta(days=RELEASE_DAY)
    next_offer = loop.recommend(at, 60)
    assert loop.calibrated
    assert loop._item_parameters(next_offer.question_id).b == 1.3
    assert loop._routes[next_offer][0] == "warm_lkt"
    assert loop.states[skill].memory == memory
    assert loop.proof_states[skill] == proof
    assert loop.states[skill].n_answers == 1
    assert loop.record("cold", offered, closed, [receipt]) is row
    assert loop.states[skill].n_answers == 1


@pytest.mark.parametrize(("handoff", "phase"), [("evidence", "irt"), ("off", "warm_lkt")])
def test_clean_answers_drive_a_switch_only_after_calibration(integration, handoff, phase):
    base = setup_loop(integration)
    trusted = set(base.graph.items) - {"unsafe"}
    loop = ReadinessLoop(base.graph, base.expected, trusted, integration, "student", START,
                         snapshot=dict.fromkeys(trusted, 0.25), handoff=handoff,
                         fitted=dict.fromkeys(("neutral", "calibrated"), (0.0, -1.0, 0.0, 0.0, 0.0, 0.0)))
    loop.enter([{"course_id": "course"}])
    for i in range(MIN_CLEAN_CALIBRATED):
        at = START + timedelta(minutes=i)
        offer = loop._pick("base", at, 60, set(), "practice")
        assert loop._routes[offer][0] == "cold_lkt"
        closed = at + timedelta(seconds=30)
        loop.record(str(i), offer, closed, [answer(f"answer-{i}", offer, closed)])
    assert len(loop._clean["base"]) == MIN_CLEAN_CALIBRATED
    assert not loop._switched

    at = START + timedelta(days=RELEASE_DAY)
    loop._adopt(at)
    offer = loop._pick("base", at, 60, set(), "practice")
    assert loop._routes[offer][0] == phase
    closed = at + timedelta(seconds=30)
    loop.record("warm", offer, closed, [answer("warm-answer", offer, closed)])
    assert ("base" in loop._switched) == (handoff == "evidence")
    if handoff == "evidence":
        assert loop.forecasts["irt_1"]["n"] == 1
