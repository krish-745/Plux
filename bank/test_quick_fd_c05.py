import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item, item_graph
from bank.families.quick_fd_c05.gen import FAMILY, generate


EXPECTED = {
    ("des_building_palettes", "medium"): 3,
    ("des_building_palettes", "hard"): 3,
    ("des_colour_theory", "hard"): 3,
    ("des_size_and_weight", "medium"): 3,
    ("des_size_and_weight", "hard"): 3,
    ("des_target_size", "medium"): 3,
    ("des_working_in_a_design_tool_styles", "medium"): 3,
}


def test_requested_leaf_bands_have_distinct_exact_numeric_checks():
    items = generate(seed=0)
    observed = Counter((item["tests"][0]["skill"], band(item["difficulty_raw"])) for item in items)
    assert observed == EXPECTED
    assert len(items) == 21
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item_graph(item) == "design"
        assert item["family"] == FAMILY
        assert item["format"] == "numeric"
        assert item["difficulty_parts"] == dict.fromkeys(("concepts", "length", "insight", "calculation"), 2 if band(item["difficulty_raw"]) == "medium" else 3)
        assert item["difficulty_raw"] == (8 if band(item["difficulty_raw"]) == "medium" else 12)
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert all(item["hint"][key].strip() for key in ("nudge", "step"))
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 2)[0], "w": 1.0}]


def test_positional_seed_and_stored_rows_are_deterministic():
    items = generate(0)
    assert items == generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(item["answer"])
        assert abs(answer - answer) <= item["tolerance"]
        assert abs((answer - 1) - answer) > item["tolerance"]
        assert abs((answer + 1) - answer) > item["tolerance"]


def test_palette_hue_hierarchy_and_hit_target_hand_checks():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_fd_c05_des_building_palettes_medium_01"] == "152"
    assert answers["g_quick_fd_c05_des_building_palettes_hard_01"] == "124"
    assert answers["g_quick_fd_c05_des_building_palettes_hard_03"] == "57"
    assert answers["g_quick_fd_c05_des_colour_theory_hard_02"] == "355"
    assert answers["g_quick_fd_c05_des_colour_theory_hard_03"] == "115"
    assert answers["g_quick_fd_c05_des_size_and_weight_hard_02"] == "1"
    assert answers["g_quick_fd_c05_des_target_size_medium_01"] == "2"
