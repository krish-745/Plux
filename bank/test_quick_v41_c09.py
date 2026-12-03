import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.families.quick_v41_c09 import gen


def test_all_numeric_items_match_independent_checks():
    items = gen.generate()
    cases = {(skill, level): case for skill, level, case in gen.cases()}
    assert len(items) == 24
    assert all(item["format"] == "numeric" for item in items)
    assert all(item["tolerance"] == 0 for item in items)
    assert not [stem for stem, count in Counter(item["question_text"] for item in items).items() if count > 1]
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)
    for item in items:
        skill = item["tests"][0]["skill"]
        level = int(item["id"][-2:]) - 1
        case = cases[skill, level]
        key = Decimal(item["answer"])
        assert key == case.result == case.checked
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert abs((key + 1) - key) > Decimal(str(item["tolerance"]))
        assert abs((key - 1) - key) > Decimal(str(item["tolerance"]))
        assert len(item["hint"]) == 2 and item["solution"]


def test_packaged_output_matches_generation():
    path = Path("bank/out/quick_v41_c09.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == gen.generate()
