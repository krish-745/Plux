from collections import Counter

from bank.common import check_item
from bank.families.quick_v42_c47 import gen


def test_items_match_independent_checks_and_numeric_tolerances():
    items = gen.generate()
    cases = list(gen.cases())
    assert len(items) == len(cases)
    for item, (skill, (_, result, checked, *_)) in zip(items, cases, strict=True):
        assert not check_item(item)
        key = int(item["answer"])
        assert skill == item["tests"][0]["skill"]
        assert result == checked == key
        assert item["tolerance"] == 0
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
        assert item["key_receipt"]["value"] == str(checked)
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["solution"]
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert len(counts) == 8
    assert all(count >= 3 for count in counts.values())


def test_generated_jsonl_matches_generator():
    import json

    path = gen.OUT / f"{gen.FAMILY}.jsonl"
    assert [json.loads(line) for line in path.read_text().splitlines()] == sorted(
        gen.generate(), key=lambda item: item["id"]
    )
