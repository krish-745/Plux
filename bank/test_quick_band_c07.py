import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c07.gen import FAMILY, generate

EXPECTED = {"deadlock_conditions", "deadlock_detection_recovery", "deadlock_prevention", "dfs", "dijkstra", "disjoint_set_union"}


def test_rows_cover_requested_skills_and_have_independent_receipts():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 18
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]


def test_stored_rows_and_exact_tolerance():
    items = generate(seed=0)
    rows = [json.loads(line) for line in (Path(__file__).parent / "out" / f"{FAMILY}.jsonl").read_text().splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        value, tol = float(item["answer"]), item["tolerance"]
        assert abs(value - value) <= tol
        assert abs((value + 1) - value) > tol
        assert abs((value - 1) - value) > tol
