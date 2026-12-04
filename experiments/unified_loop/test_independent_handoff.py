import json
from pathlib import Path
from types import SimpleNamespace

from experiments.prototype_2.simulated_learner_suite_4x import handoff_data
from experiments.unified_loop import evaluate_handoff


def bank(items):
    return SimpleNamespace(questions=items, family_jitter={})


def test_hidden_difficulty_is_independent_of_authored_rank_and_order():
    items = [
        {"id": "q1", "family": "facts", "format": "numeric", "difficulty": 1.0},
        {"id": "q2", "family": "facts", "format": "mcq", "difficulty": 10.0},
        {"id": "q3", "family": "terms", "format": "numeric", "difficulty": 2.0},
    ]
    alternative = [dict(q, difficulty=11 - q["difficulty"]) for q in reversed(items)]
    original_demands = handoff_data.assign_hidden_difficulty(bank(items))
    changed_demands = handoff_data.assign_hidden_difficulty(bank(alternative))
    assert original_demands != changed_demands
    assert {q["id"]: q["difficulty"] for q in items} == {q["id"]: q["difficulty"] for q in alternative}


def test_frozen_release_has_disjoint_calibration_and_probe_items():
    _, data = evaluate_handoff.load_release(handoff_data.DESTINATION)
    fitted = {q for row in data["calibration"] for q in row["responses"]}
    cold = {q for row in data["evaluation"] for point in row["probes"]
            for q, status, _ in point["responses"] if status == "cold"}
    assert len({row["learner"] for row in data["evaluation"]}) == 320
    assert len(data["evaluation"]) == 2304
    assert cold
    assert not (fitted & cold)


def test_frozen_replay_handoff_uses_irt_on_same_history_after_four_answers():
    report = json.loads(Path(__file__).with_name("results_independent_handoff.json").read_text())
    for scores in report["scores"].values():
        for step in ("0", "1", "2", "3"):
            assert scores["lkt_only"][step] == scores["lkt_to_irt"][step]
        for step in ("4", "5", "6", "8", "10", "12", "delayed"):
            assert scores["irt_fsrs"][step] == scores["lkt_to_irt"][step]
