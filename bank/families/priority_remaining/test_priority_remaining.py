from collections import Counter

from bank.common import check_spread
from bank.families.priority_remaining.gen import FAMILY, generate
from kg import release
from kg.gates.keygates import stored


def test_only_checked_priority_cases_are_released():
    items = {item["id"]: item for item in generate()}
    assert list(items.values()) == sorted(stored(FAMILY), key=lambda item: (item["tests"][0]["skill"], item["id"]))
    assert len(items) == len({item["question_text"] for item in items.values()}) == 300
    assert not check_spread(list(items.values()))
    released = [row for row in release.judge("cs") if row[0]["id"] in items]
    assert len(released) == 179
    assert all(not failures and tier == "machine-checked" for _, failures, _, _, tier in released)
    counts = Counter(items[row[0]["id"]]["tests"][0]["skill"] for row in released)
    assert len(counts) == 50 and min(counts.values()) == 3
