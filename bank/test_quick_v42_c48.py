from collections import Counter
from decimal import Decimal

from bank.families.quick_check import numeric_key
from bank.families.quick_v42_c48 import gen


def test_items_have_independent_numeric_checks_and_strict_tolerances():
    items = gen.generate(48)
    assert len(items) == 42
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 6 for skill in gen.BUILDERS
    }
    assert all(item["format"] == "numeric" for item in items)

    for item in items:
        skill = item["tests"][0]["skill"]
        assert skill in gen.BUILDERS
        assert item["key_receipt"]["value"]
        answer = Decimal(item["answer"])
        step = Decimal("0.0001") if "." in item["answer"] else Decimal("1")
        tolerance = Decimal(str(item["tolerance"]))
        assert tolerance == (step / 2 if "." in item["answer"] else Decimal(0))
        assert abs((answer + step) - answer) > tolerance
        assert abs((answer - step) - answer) > tolerance


def test_each_builder_agrees_with_its_independent_check():
    for skill, builder in gen.BUILDERS.items():
        from random import Random
        for level in range(3):
            case = builder(Random(f"builder:{skill}:{level}"), level)
            assert case.result == case.checked, (skill, case)
    for skill, builder in gen.ALTERNATES.items():
        from random import Random
        for level in range(3):
            case = builder(Random(f"alternate:{skill}:{level}"), level)
            assert case.result == case.checked, (skill, case)
