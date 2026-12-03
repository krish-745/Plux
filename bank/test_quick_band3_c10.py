import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c10.gen import FAMILY, generate


PAIRS = {
    ("linear_bounded_automata", "medium"),
    ("linear_map_definition", "medium"),
    ("linear_time_selection", "medium"),
    ("loop_invariant_code_motion", "medium"),
    ("loop_invariants", "medium"),
    ("lr0_slr", "medium"),
    ("lr0_slr", "hard"),
    ("m_way_search_trees", "medium"),
}


def _pair(item):
    return item["tests"][0]["skill"], "hard" if item["difficulty_raw"] == 12 else "medium"


def test_three_exact_checks_cover_each_requested_unit_band():
    items = generate(seed=0)
    assert Counter(_pair(item) for item in items) == dict.fromkeys(PAIRS, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert item["difficulty_raw"] == (8 if _pair(item)[1] == "medium" else 12)
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80


def test_generated_rows_match_stored_rows_and_integer_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        assert abs(answer - answer) <= tolerance
        assert not abs((answer - 1) - answer) <= tolerance
        assert not abs((answer + 1) - answer) <= tolerance


def test_representative_target_specific_results():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c10_linear_bounded_automata_medium_01"] == "192"
    assert answers["g_quick_band3_c10_linear_map_definition_medium_03"] == "29"
    assert answers["g_quick_band3_c10_linear_time_selection_medium_01"] == "4"
    assert answers["g_quick_band3_c10_loop_invariants_medium_01"] == "161"
    assert answers["g_quick_band3_c10_loop_invariant_code_motion_medium_02"] == "9"
    assert answers["g_quick_band3_c10_lr0_slr_hard_01"] == "2"
    assert answers["g_quick_band3_c10_lr0_slr_hard_02"] == "3"
    assert answers["g_quick_band3_c10_lr0_slr_hard_03"] == "3"
