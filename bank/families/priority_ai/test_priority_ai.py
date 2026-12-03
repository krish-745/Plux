import json
from collections import Counter
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.priority_ai.gen import BUILDERS, FAMILY, generate

ROOT = Path(__file__).resolve().parents[3]


def test_ai_priority_bank_matches_fixed_cases():
    items = generate()
    assert items == generate()
    assert len(BUILDERS) == 10
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(BUILDERS, 6)
    assert len({item["question_text"] for item in items}) == len(items)
    assert not check_spread(items)
    for item in items:
        assert not check_item(item)
    content = (ROOT / "bank" / "out" / f"{FAMILY}.jsonl").read_text(encoding="utf-8")
    assert [json.loads(line) for line in content.splitlines()] == sorted(items, key=lambda item: item["id"])
