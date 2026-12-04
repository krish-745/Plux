from collections import Counter
from fractions import Fraction

from bank.families.quick_check import numeric_key
from bank.families.quick_v42_c52 import gen


def test_items_match_independent_checks_and_reject_adjacent_answers():
    items = gen.generate()
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)
    cases = {case.prompt: case for builder in gen.BUILDERS for case in builder()}
    assert len(cases) == len(items)
    for item in items:
        case = cases[item["question_text"]]
        assert case.result == case.checked
        assert item["format"] == "numeric"
        assert item["answer"] == numeric_key(case.checked)
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert item["tests"][0]["skill"] in gen.UNITS
        assert item["tolerance"] == 0
        key = Fraction(item["answer"])
        assert abs(key - case.result) <= item["tolerance"]
        assert abs(key - 1 - case.result) > item["tolerance"]
        assert abs(key + 1 - case.result) > item["tolerance"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]
