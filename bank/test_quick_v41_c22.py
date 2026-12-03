from collections import Counter
from decimal import Decimal
from fractions import Fraction

from kg.gates.g1_shape import check

from bank.families.quick_v41_c22 import gen


def test_all_cases_have_independent_numeric_keys_and_pass_production_g1():
    items = gen.generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 3 for skill in gen.BUILDERS
    }
    assert Counter(item["tolerance"] == 0 for item in items) == {True: 20, False: 4}

    for skill, builder in gen.BUILDERS.items():
        cases = builder()
        skill_items = [item for item in items if item["tests"][0]["skill"] == skill]
        assert len(cases) == len(skill_items) == 3
        for item, (_, result, independent, _, _, _) in zip(skill_items, cases, strict=True):
            assert result == independent
            decimal_requested = "Round the answer to 2 decimal places." in item["question_text"]
            if result.denominator == 1:
                assert not decimal_requested
                assert item["answer"] == str(result.numerator)
                assert item["tolerance"] == 0
                step = Decimal(1)
            else:
                assert decimal_requested
                assert item["answer"] == f"{float(result):.2f}"
                assert item["tolerance"] == 0.005
                step = Decimal("0.01")
            assert Fraction(item["key_receipt"]["value"]) == Fraction(item["answer"])
            key = Decimal(item["answer"])
            tolerance = Decimal(str(item["tolerance"]))
            assert abs((key - step) - key) > tolerance
            assert abs((key + step) - key) > tolerance
            assert item["hint"]["nudge"] and item["hint"]["step"]
            assert item["solution"]
            assert check({**item, "kind": "question", "source": "generated"}, item) == []
