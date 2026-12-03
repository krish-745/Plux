import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c05.gen import FAMILY, generate


def test_targets_generate_three_distinct_hard_numeric_checks_with_receipts():
    items = generate(0)
    expected = {
        "cfl_closure_properties", "chomsky_hierarchy", "classic_sync_problems",
        "clr_lalr", "cnf_gnf", "combinational_analysis_procedure",
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(expected, 3)
    assert len(items) == 18
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert int(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}


def test_stored_rows_match_generator_and_integer_tolerance_is_exact():
    items = generate(0)
    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])

    for item in items:
        key = int(item["answer"])
        assert abs(key - key) <= item["tolerance"]
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
