import json
from collections import Counter
from pathlib import Path

from bank.common import PARTS, check_item
from bank.families.quick_v42_c11 import gen

OUT = Path(__file__).resolve().parent / "out" / "quick_v42_c11.jsonl"

def test_generated_items_are_independently_checked_and_well_formed():
    items = gen.generate()
    rows = [json.loads(line) for line in OUT.read_text().splitlines()]
    assert rows == items
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 3 for skill in gen.ITEMS_BY_SKILL
    }
    required = {
        "id", "family", "question_text", "source_kind", "needs_figure",
        "checked_by", "key_receipt", "solution", "hint", "tests",
        "difficulty_parts", "difficulty_raw", "format", "answer",
        "answer_value", "tolerance",
    }
    for item in items:
        assert set(item) == required
        assert set(item["difficulty_parts"]) == set(PARTS)
        assert all(1 <= item["difficulty_parts"][part] <= 4 for part in PARTS)
        assert sum(item["difficulty_parts"].values()) == item["difficulty_raw"]
        assert check_item(item) == []
        assert item["family"] == gen.FAMILY
        assert item["id"].startswith(f"g_{gen.FAMILY}_")
        assert item["format"] == "numeric"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["tolerance"] == 0
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"] and all(item["hint"].values())
        assert float(item["answer"]) == gen.INDEPENDENT_KEYS[item["id"]]

def test_integer_tolerance_rejects_adjacent_values():
    for item in gen.generate():
        key = int(item["answer"])
        tolerance = item["tolerance"]
        assert abs((key - 1) - key) > tolerance
        assert abs((key + 1) - key) > tolerance
