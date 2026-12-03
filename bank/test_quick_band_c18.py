import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c18.gen import FAMILY, generate

EXPECTED = {'partial_orders', 'peterson_hardware_sync', 'pda', 'parse_trees_ambiguity', 'performance_metrics', 'parameter_passing_modes', 'parser_conflicts', 'pda_cfg_equivalence'}
BANDS = {'parameter_passing_modes': 'hard', 'parse_trees_ambiguity': 'hard', 'parser_conflicts': 'hard', 'partial_orders': 'hard', 'pda': 'hard', 'pda_cfg_equivalence': 'hard', 'performance_metrics': 'hard', 'peterson_hardware_sync': 'hard'}
RAW = {"hard": (12, 3), "medium": (8, 2)}


def test_three_checked_items_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 3 * len(EXPECTED)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        raw, part = RAW[BANDS[item["tests"][0]["skill"]]]
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == raw
        assert item["difficulty_parts"] == dict.fromkeys(("concepts", "length", "insight", "calculation"), part)
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["id"].startswith(f"g_{FAMILY}_{item['tests'][0]['skill']}_")


def test_generated_rows_match_stored_rows():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])


def test_tolerance_is_exact_or_half_unit_in_last_place():
    for item in generate(seed=0):
        decimals = len(item["answer"].split(".")[1]) if "." in item["answer"] else 0
        assert item["tolerance"] == (0 if decimals == 0 else 0.5 * 10 ** -decimals)
        assert not abs(float(item["answer"]) + 1 - float(item["answer"])) <= item["tolerance"]


def test_hand_check_representative_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c18_parameter_passing_modes_01"] == "76"
    assert answers["g_quick_band_c18_performance_metrics_01"] == "1276.6"
    assert answers["g_quick_band_c18_parse_trees_ambiguity_01"] == "10"
