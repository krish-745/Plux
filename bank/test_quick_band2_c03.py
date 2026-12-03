import json
from collections import Counter
from pathlib import Path

import pytest

from bank.common import check_item
from bank.families.quick_band2_c03.gen import FAMILY, generate

EXPECTED = ['coding_standards_reviews', 'x_hyperparameter_tuning_grid_random_bayesian', 'x_linear_algebra_svd', 'x_missing_values', 'x_model_choice', 'x_python_for_ml_pandas', 'x_recommender_systems_ranking', 'x_tensorflow_keras']
RAW = 9


def test_three_checks_cover_each_requested_unit():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == RAW == sum(item["difficulty_parts"].values())
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["answer"] not in item["hint"]["nudge"].split()


def test_generated_rows_match_stored_rows_and_are_deterministic():
    items = generate(seed=0)
    assert items == generate(seed=0)
    with pytest.raises(ValueError):
        generate(seed=1)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])


def test_hand_checked_keys():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band2_c03_x_hyperparameter_tuning_grid_random_bayesian_01"] == "28"
    assert answers["g_quick_band2_c03_coding_standards_reviews_01"] == "6"
    assert answers["g_quick_band2_c03_x_python_for_ml_pandas_02"] == "1"
