from dataclasses import replace
from datetime import UTC, datetime, timedelta

from prototype.api.engine2.picker import Candidate, pick

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def test_picker_same_pick_over_120_students():
    items = [Candidate(f"item-{i}", 1, 0, .25, "machine-checked", 3) for i in range(10)]
    def picks(bank):
        return [pick(f"test-{i}", "test-unit", 0, bank, 3, NOW) for i in range(120)]

    first = picks(items)
    assert first == picks(list(reversed(items)))
    assert len({item_id for item_id, _ in first}) == len(items)


def test_picker_empty_set_returns_reason():
    item = Candidate("item", 1, 0, .25, "machine-checked", 3)
    args = ("test-student", "test-unit", 0)
    assert pick(*args, [], 3, NOW) == (None, "no_items")
    assert pick(*args, [replace(item, trust="proposed")], 3, NOW) == (None, "all_untrusted")
    assert pick(*args, [item], 3, NOW, seen={"item": NOW - timedelta(days=1)}) == (None, "all_seen")
    assert pick(*args, [replace(item, needs_figure=True)], 3, NOW) == (None, "no_items")
    assert pick(*args, [item], 3, NOW, notebook={"item"}) == (None, "no_items")
