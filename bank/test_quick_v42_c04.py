import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v42_c04 import gen


def test_generated_numeric_items_and_independent_keys():
    items = gen.generate(0)
    assert len(items) == 48
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.SKILLS, 6)
    cases = {}
    for skill in gen.SKILLS:
        for level in range(3):
            for alternate in (False, True):
                case = gen.build(skill, None, level, alternate)
                cases[skill, case.prompt] = case
    for item in items:
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert not check_item(item)
        skill = item["tests"][0]["skill"]
        case = cases[skill, item["question_text"]]
        assert Fraction(item["answer"]) == case.checked == case.result
        key = Fraction(item["answer"])
        assert abs(key - 1) > item["tolerance"]
        assert abs(key + 1) > item["tolerance"]
        assert item["hint"]["nudge"] != item["hint"]["step"]


def test_packaged_output_matches_generator():
    rows = [json.loads(line) for line in (Path(__file__).parent / "out" / "quick_v42_c04.jsonl").read_text().splitlines()]
    assert rows == gen.generate(0)
