import json
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v42_c01.gen import UNITS, build


def test_generated_items_and_independent_keys():
    items = build()
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    expected = {unit for unit, _, _ in UNITS}
    assert {item["tests"][0]["skill"] for item in items} == expected
    for item in items:
        assert not check_item(item)
        assert item["key_receipt"]["value"] == item["answer"]
        step = Decimal("0.01") if "." in item["answer"] else Decimal("1")
        key = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        assert abs((key + step) - key) > tolerance
        assert abs((key - step) - key) > tolerance


def test_packaged_output_matches_generation():
    path = Path(__file__).resolve().parent / "out" / "quick_v42_c01.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == sorted(build(), key=lambda item: item["id"])
