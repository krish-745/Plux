import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v42_c10 import gen


def test_generated_items_match_independent_keys_and_shape():
    items = gen.generate()
    assert len(items) == 15
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "dcf_pcf": 3,
        "deadlock_conditions": 3,
        "deadlock_detection_recovery": 3,
        "deadlock_prevention": 3,
        "dfs_iterative_deepening": 3,
    }
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(not check_item(item) for item in items)
    for item, case in zip(items, gen.CASES, strict=True):
        skill, stem, result, checked, method, nudge, step, solution = case
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert item["answer"] == str(checked) == str(result)
        assert item["answer_value"] == float(checked)
        assert item["tolerance"] == 0
        assert item["key_receipt"] == {"method": method, "value": str(checked)}
        assert item["question_text"] == stem
        assert item["hint"] == {"nudge": nudge, "step": step}
        assert solution in item["solution"]
        key = Fraction(item["answer"])
        for adjacent in (key - 1, key + 1):
            assert abs(adjacent - key) > Fraction(str(item["tolerance"]))


def test_packaged_jsonl_matches_generator():
    path = Path(__file__).parent / "out" / "quick_v42_c10.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == gen.generate()
