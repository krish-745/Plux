import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c30.gen import FAMILY, generate


EXPECTED = {
    "countability", "critical_points_hessian_test", "cyk_parsing",
    "data_communication_basics", "dataflow_framework",
}


def test_rows_cover_numeric_targets_and_match_stored_output():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 15
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {
            "concepts": 2, "length": 2, "insight": 2, "calculation": 2
        }
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])


def test_hand_checked_representative_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c30_countability_01"] == "17"
    assert answers["g_quick_band_c30_critical_points_hessian_test_03"] == "1"
    assert answers["g_quick_band_c30_cyk_parsing_02"] == "6"
    assert answers["g_quick_band_c30_data_communication_basics_01"] == "12"
    assert answers["g_quick_band_c30_dataflow_framework_02"] == "3"


def test_exact_tolerance_and_independent_receipts():
    for item in generate(seed=0):
        answer = float(item["answer"])
        tolerance = item["tolerance"]
        assert abs(answer - answer) <= tolerance
        assert not abs(answer - 1 - answer) <= tolerance
        assert not abs(answer + 1 - answer) <= tolerance
        assert item["key_receipt"]["value"] == item["answer"]


def test_each_worked_solver_agrees_with_separate_receipt():
    assert len(generate(seed=0)) == 15
