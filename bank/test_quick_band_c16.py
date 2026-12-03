import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c16.gen import FAMILY, generate


EXPECTED = {
    "modelling_with_recurrences": [34, 19, 64],
    "multi_cycle_datapath": [108, 504, 118.5],
    "moore_mealy": [3, 3, 6],
}


def test_three_calculated_hard_checks_cover_each_retained_leaf():
    items = generate(seed=0)
    assert len(items) == 9
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for skill, expected in EXPECTED.items():
        selected = [item for item in items if item["tests"][0]["skill"] == skill]
        assert [float(item["answer"]) for item in selected] == expected
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(item["answer"])
        assert abs(answer - item["answer_value"]) <= item["tolerance"]
        assert abs(answer + 1 - answer) > item["tolerance"]
        assert abs(answer - 1 - answer) > item["tolerance"]
