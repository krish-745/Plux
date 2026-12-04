from collections import Counter
import json
from pathlib import Path

import pytest

from bank.scripts.gs_prelims.check import grade, reference

ITEMS = json.loads(Path(__file__).with_name("items.json").read_text())


@pytest.mark.parametrize("item", ITEMS, ids=lambda item: item["id"])
def test_known_answer_and_blank(item):
    assert item["reason"]
    assert len(set(item["options"])) == 4
    assert grade(item, reference(item)) == 1
    assert grade(item, None) == grade(item, "") == 0
    assert sum(grade(item, option) for option in range(4)) == 1


def test_key_position_balance():
    assert Counter(map(reference, ITEMS)) == Counter({position: 2 for position in range(4)})
