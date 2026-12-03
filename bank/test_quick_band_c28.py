import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c28.gen import FAMILY, generate


HARD = {
    "x_locks_and_mutexes", "x_operating_systems_scheduling", "x_osi_model", "x_spatial_reasoning",
}
MEDIUM = {
    "adt_interface_vs_implementation", "algorithm_specification",
    "assembly_line_scheduling", "bcd_adder_multiplier",
}


def test_three_numeric_items_cover_each_requested_target_and_receipt():
    items = generate(seed=0)
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(HARD | MEDIUM, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == (12 if item["tests"][0]["skill"] in HARD else 8)
        assert item["difficulty_parts"] == dict(zip(
            ("concepts", "length", "insight", "calculation"),
            (3, 3, 3, 3) if item["difficulty_raw"] == 12 else (2, 2, 2, 2), strict=True))
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"] == [{"skill": item["tests"][0]["skill"], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_exact_tolerance():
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


def test_hand_check_examples_for_schedule_encapsulation_and_assembly_line():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c28_x_operating_systems_scheduling_01"] == "39"
    assert answers["g_quick_band_c28_x_osi_model_01"] == "4144"
    assert answers["g_quick_band_c28_assembly_line_scheduling_01"] == "22"
    assert answers["g_quick_band_c28_bcd_adder_multiplier_01"] == "2"
    assert answers["g_quick_band_c28_x_locks_and_mutexes_01"] == "3"
    assert answers["g_quick_band_c28_adt_interface_vs_implementation_01"] == "2"
    assert answers["g_quick_band_c28_algorithm_specification_01"] == "1"
