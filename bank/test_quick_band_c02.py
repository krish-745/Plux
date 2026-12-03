import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c02.gen import FAMILY, generate


def test_generated_items_have_coverage_hard_band_and_independent_receipts():
    items = generate(seed=23)
    expected_coverage = {
        "distributions_outliers": 3,
        "simulating_distributions": 3,
        "exploratory_data_analysis": 3,
        "overfitting_underfitting": 3,
        "x_statistics_questions": 3,
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == expected_coverage
    assert len(items) == 15
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    independent_answers = {
        "g_quick_band_c02_distributions_outliers_01": 17,
        "g_quick_band_c02_distributions_outliers_02": 1,
        "g_quick_band_c02_distributions_outliers_03": 15,
        "g_quick_band_c02_simulating_distributions_01": 20,
        "g_quick_band_c02_simulating_distributions_02": 60,
        "g_quick_band_c02_simulating_distributions_03": 1,
        "g_quick_band_c02_exploratory_data_analysis_01": 6,
        "g_quick_band_c02_exploratory_data_analysis_02": 5,
        "g_quick_band_c02_exploratory_data_analysis_03": 76,
        "g_quick_band_c02_overfitting_underfitting_01": 2,
        "g_quick_band_c02_overfitting_underfitting_02": 2,
        "g_quick_band_c02_overfitting_underfitting_03": 2,
        "g_quick_band_c02_x_statistics_questions_01": 125,
        "g_quick_band_c02_x_statistics_questions_02": 120,
        "g_quick_band_c02_x_statistics_questions_03": 120,
    }
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_parts"] == {
            "concepts": 3, "length": 3, "insight": 3, "calculation": 3,
        }
        assert item["difficulty_raw"] == 12
        assert item["tolerance"] == 0
        assert item["hint"].keys() == {"nudge", "step"}
        # Independently re-evaluated fixtures and the generator's second-method receipt agree.
        expected = independent_answers[item["id"]]
        assert int(item["answer"]) == expected
        assert item["key_receipt"]["value"] == str(expected)


def test_stored_rows_match_generation_and_reject_one_unit_offsets():
    items = generate(seed=0)
    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])

    for item in items:
        key = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - key) <= tolerance
        assert accepts(key)
        assert not accepts(key - 1)
        assert not accepts(key + 1)
