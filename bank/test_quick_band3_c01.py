import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c01.gen import FAMILY, generate


EXPECTED = {
    "anova", "bayesian_case_studies", "bayesian_vs_frequentist", "beta_binomial_model",
    "bias_variance_decomposition", "box_jenkins", "chi_square_tests", "co_game_theory",
}


def test_three_medium_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["tolerance"] in (0, 0.0000005)
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert abs(float(item["answer"]) - item["answer_value"]) < 1e-12
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_exact_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in [*items, *rows]:
        answer = Fraction(item["answer"])
        tolerance = Fraction(str(item["tolerance"]))
        assert abs(answer - answer) <= tolerance
        if tolerance:
            half_unit = tolerance
            assert "Round to 6 decimal places." in item["question_text"]
            assert abs((answer + half_unit) - answer) <= tolerance
            assert abs((answer - half_unit) - answer) <= tolerance
            assert abs((answer + 2 * half_unit) - answer) > tolerance
            assert abs((answer - 2 * half_unit) - answer) > tolerance
        else:
            assert abs((answer - 1) - answer) > tolerance
            assert abs((answer + 1) - answer) > tolerance


def test_representative_hand_checks():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c01_anova_01"] == "12"
    assert answers["g_quick_band3_c01_beta_binomial_model_01"] == "0.200000"
    assert answers["g_quick_band3_c01_co_game_theory_01"] == "2"
