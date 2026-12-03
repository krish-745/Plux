import json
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
    v37 = json.loads((release.OUT / "bank_v37.json").read_text(encoding="utf-8"))
    v37_ids = items.keys() & v37["bands"].keys()
    rows = [row for row in release.judge("cs") if row[0]["id"] in items]
    released = [row for row in rows if row[4] == "machine-checked"]
    assert len(released) == 179
    assert {q["id"] for q, *_ in released} == v37_ids
    assert all(not failures for _, failures, _, _, _ in released)
    assert all(tier == "proposed" for q, _, _, _, tier in rows if q["id"] not in v37_ids)
    counts = Counter(items[row[0]["id"]]["tests"][0]["skill"] for row in released)
    assert len(counts) == 50 and min(counts.values()) == 3
