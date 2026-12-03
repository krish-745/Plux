from collections import Counter
from fractions import Fraction
from unittest.mock import patch

from bank.families.quick_v41_c08 import gen as family
from bank.families.quick_check import numeric_key
from kg.gates.g1_shape import check as g1


def test_items_match_independent_checks_and_integer_tolerance():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    with (
        patch.object(family, "BUILDERS", {skill: record(skill, builder) for skill, builder in family.BUILDERS.items()}),
        patch.object(family, "ALTERNATES", {skill: record(skill, builder) for skill, builder in family.ALTERNATES.items()}),
    ):
        items = family.generate(0)

    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 6 for skill in family.BUILDERS
    }
    assert set(family.BUILDERS) == set(family.SKILLS)
    for item in items:
        skill = item["tests"][0]["skill"]
        case = cases[skill, item["question_text"]]
        assert case.result == case.checked
        assert item["format"] == "numeric"
        assert item["answer"] == numeric_key(case.checked)
        assert item["tolerance"] == 0
        key = Fraction(item["answer"])
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]


def test_g1_shape_accepts_all_generated_items():
    for item in family.generate(0):
        question = {**item, "kind": "question", "source": "generated"}
        assert not g1(question, item)
