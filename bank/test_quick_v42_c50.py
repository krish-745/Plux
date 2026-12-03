from collections import Counter
from fractions import Fraction
from unittest.mock import patch

from bank.families.quick_check import DECIMAL_PLACES, numeric_key
from bank.families.quick_v42_c50 import gen


def test_quick_checks_have_independent_numeric_keys_and_exact_tolerances():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    with (
        patch.object(gen, "BUILDERS", {skill: record(skill, builder) for skill, builder in gen.BUILDERS.items()}),
        patch.object(gen, "ALTERNATES", {skill: record(skill, builder) for skill, builder in gen.ALTERNATES.items()}),
    ):
        items = gen.generate()

    assert len(items) == 48
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.BUILDERS, 6)
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(item["format"] == "numeric" for item in items)

    for item in items:
        skill = item["tests"][0]["skill"]
        stem = item["question_text"].removesuffix(
            f" Enter the answer as a decimal rounded to {DECIMAL_PLACES} places."
        )
        case = cases[skill, stem]
        assert case.result == case.checked
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        key = Fraction(item["answer"])
        step = Fraction(1, 10 ** DECIMAL_PLACES) if "." in item["answer"] else Fraction(1)
        expected_tolerance = float(step / 2) if "." in item["answer"] else 0
        assert item["tolerance"] == expected_tolerance
        assert abs((key + step) - key) > Fraction(str(item["tolerance"]))
        assert abs((key - step) - key) > Fraction(str(item["tolerance"]))
        assert item["answer"] == numeric_key(case.result)


def test_every_item_has_two_hint_rungs_and_solution():
    items = gen.generate()
    assert all(set(item["hint"]) == {"nudge", "step"} for item in items)
    assert all(item["hint"]["nudge"] and item["hint"]["step"] for item in items)
    assert all(item["solution"] and item["key_receipt"] for item in items)
