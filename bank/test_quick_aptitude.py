from collections import Counter
import json
from pathlib import Path

from bank.common import check_item
from bank.families.quick_aptitude.gen import BUILDERS, FAMILY, generate
from prototype.api import grading
from bank.mocks.build import _grade_item
from bank.mocks.supply import Item


def test_quick_aptitude_receipts_and_supply():
    items = sorted(generate(), key=lambda item: item["id"])
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    assert items == [json.loads(line) for line in path.read_text().splitlines()]
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items) == {
        (unit, difficulty): 3 for unit in BUILDERS for difficulty in (6, 8)
    }
    for item in items:
        assert not check_item(item)
        assert item["answer"] == item["key_receipt"]["value"]
        key = grading.parse_key("numeric", item["answer"], None)
        supplied = Item("numeric", key, None, item["tolerance"], None, 0)
        assert _grade_item(supplied, int(item["answer"]))
        assert not _grade_item(supplied, int(item["answer"]) - 1)
        assert not _grade_item(supplied, int(item["answer"]) + 1)
