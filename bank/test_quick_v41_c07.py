from collections import Counter

from bank.families.quick_v41_c07 import gen


def test_keys_match_independent_receipts_and_adjacent_integer_answers_fail():
    items = gen.generate()
    assert items
    for item in items:
        key = int(item["answer"])
        checked = int(item["key_receipt"]["value"])
        assert item["format"] == "numeric"
        assert key == checked
        assert item["tolerance"] == 0
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]


def test_stems_are_unique_and_each_covered_unit_has_three_items():
    items = gen.generate()
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)
    for item in items:
        assert item["tests"][0]["skill"] in gen.UNITS
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]
