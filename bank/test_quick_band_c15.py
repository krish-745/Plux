import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c15.gen import FAMILY, generate


EXPECTED = {"longest_common_subsequence", "master_theorem", "matrix_chain_multiplication",
            "maximum_subarray", "memoization_vs_tabulation", "memory_hierarchy"}


def test_generated_hard_rows_cover_numeric_targets_and_receipts():
    items = generate(seed=0)
    assert Counter(it["tests"][0]["skill"] for it in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 18
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)
    for it in items:
        assert not check_item(it)
        assert it["format"] == "numeric"
        assert it["difficulty_raw"] == 12
        assert it["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert it["tolerance"] == 0
        assert it["answer"] == it["key_receipt"]["value"]
        assert it["checked_by"] != it["key_receipt"]["method"]
        assert float(it["answer"]) == it["answer_value"]
        assert set(it["hint"]) == {"nudge", "step"}


def test_generated_rows_equal_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda it: it["id"])
    for it in items:
        answer = float(it["answer"])
        assert abs(answer - answer) <= it["tolerance"]
        assert abs((answer + 1) - answer) > it["tolerance"]
        assert abs((answer - 1) - answer) > it["tolerance"]


def test_hand_check_representative_answers():
    answers = {it["id"]: it["answer"] for it in generate(seed=0)}
    assert answers["g_quick_band_c15_longest_common_subsequence_01"] == "4"
    assert answers["g_quick_band_c15_matrix_chain_multiplication_02"] == "26000"
    assert answers["g_quick_band_c15_memory_hierarchy_01"] == "8"
