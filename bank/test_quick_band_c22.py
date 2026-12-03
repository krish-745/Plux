import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c22.gen import FAMILY, generate

EXPECTED = {'relation_properties', 'rules_of_inference', 'rice_theorem', 'reliable_data_transfer', 'relation_closures', 'risc_vs_cisc', 'relational_algebra', 'relational_calculus'}
BANDS = {'relation_closures': 'hard', 'relation_properties': 'hard', 'relational_algebra': 'hard', 'relational_calculus': 'hard', 'reliable_data_transfer': 'hard', 'rice_theorem': 'hard', 'risc_vs_cisc': 'hard', 'rules_of_inference': 'hard'}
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
    assert answers["g_quick_band_c22_risc_vs_cisc_01"] == "167.50"
    assert answers["g_quick_band_c22_relation_properties_03"] == "355"
    assert answers["g_quick_band_c22_reliable_data_transfer_03"] == "2006"
