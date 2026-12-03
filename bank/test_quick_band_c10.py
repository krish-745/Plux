import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c10.gen import FAMILY, generate


EXPECTED = {
    "floating_point_ieee754", "floyd_warshall", "fractional_knapsack",
    "frame_allocation_thrashing", "free_space_management", "fsm_design",
    "fsm_state_reduction", "functional_dependencies",
}


def test_generated_rows_are_exact_unique_and_cover_all_missing_hard_leaves():
    items = generate(seed=0)
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"][0]["skill"] in EXPECTED


def test_generated_items_match_stored_rows_and_reject_adjacent_answers():
    items = generate(seed=0)
    path = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda row: row["id"])
    for item in items:
        answer = float(item["answer"])
        tol = item["tolerance"]
        assert abs(answer-answer) <= tol
        assert abs((answer-1)-answer) > tol
        assert abs((answer+1)-answer) > tol


def test_representative_hand_calculations():
    answers = {i["id"]: i["answer"] for i in generate(seed=0)}
    assert answers["g_quick_band_c10_floyd_warshall_01"] == "8"
    assert answers["g_quick_band_c10_functional_dependencies_01"] == "3"
