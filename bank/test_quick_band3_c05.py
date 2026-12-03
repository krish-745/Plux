import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c05.gen import FAMILY, generate


EXPECTED = {
    "statistical_outliers", "step_counting", "stochastic_gradient_descent", "taylor_two_var",
    "ts_outliers_anomalies", "var_models", "x_bias_variance_trade_off", "x_calculus_derivatives",
}


def test_three_exact_medium_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items) == {
        (skill, 8): 3 for skill in EXPECTED
    }
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"] == [{
            "skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0,
        }]


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_hand_calculations():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c05_statistical_outliers_01"] == "1"
    assert answers["g_quick_band3_c05_step_counting_01"] == "36"
    assert answers["g_quick_band3_c05_stochastic_gradient_descent_01"] == "5"
    assert answers["g_quick_band3_c05_var_models_01"] == "6"
    assert answers["g_quick_band3_c05_x_calculus_derivatives_01"] == "45"
