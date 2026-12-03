import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c06.gen import FAMILY, generate


TARGETS = {
    ("x_calculus_gradients", "medium"),
    ("x_frequency_counting", "medium"),
    ("x_partial_derivatives", "medium"),
    ("x_recursion_and_backtracking_permutations", "medium"),
    ("x_sliding_window", "medium"),
}


def test_coverage_band_parts_receipts_and_unique_ids():
    items = generate(0)
    coverage = Counter((item["tests"][0]["skill"], item["difficulty_raw"])
                       for item in items)
    expected = Counter({(skill, 8 if band == "medium" else 12): 3
                        for skill, band in TARGETS})
    assert coverage == expected
    assert len(items) == 15
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item), item["id"]
        assert item["format"] == "numeric"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80
        if item["difficulty_raw"] == 8:
            assert item["difficulty_parts"] == {
                "concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        else:
            assert item["difficulty_parts"] == {
                "concepts": 3, "length": 3, "insight": 3, "calculation": 3}


def test_generated_rows_match_stored_rows_and_have_exact_integer_tolerance():
    items = generate(0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in rows:
        answer = int(item["answer"])
        assert abs(answer - int(item["key_receipt"]["value"])) == 0
        assert abs(answer - answer) <= item["tolerance"]
        assert abs(answer - 1) > item["tolerance"]
        assert abs(answer + 1) > item["tolerance"]


def test_representative_computations():
    answers = {item["id"]: item["answer"] for item in generate(0)}
    assert answers["g_quick_band3_c06_x_partial_derivatives_medium_01"] == "16"
    assert answers["g_quick_band3_c06_x_sliding_window_medium_01"] == "9"
    assert answers["g_quick_band3_c06_x_calculus_gradients_medium_01"] == "68"
