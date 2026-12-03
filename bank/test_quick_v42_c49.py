from collections import Counter
from decimal import Decimal
from fractions import Fraction
from unittest.mock import patch

from bank.families.quick_v42_c49 import gen as family
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key


EXPECTED_SKILLS = {
    "mv_probability_inequalities",
    "mvn_linear_functions",
    "mvn_quadratic_forms",
    "nia_pso",
    "nonlinear_regression",
    "nonparametric_bayes",
    "nonparametric_regression",
}


def test_items_match_independent_checks_and_exact_tolerances():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            item_case = builder(rng, level)
            cases[skill, item_case.prompt] = item_case
            return item_case
        return remember

    with (
        patch.object(family, "BUILDERS", {skill: record(skill, builder) for skill, builder in family.BUILDERS.items()}),
        patch.object(family, "ALTERNATES", {skill: record(skill, builder) for skill, builder in family.ALTERNATES.items()}),
    ):
        items = family.generate(0)

    assert all(item["format"] == "numeric" for item in items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == EXPECTED_SKILLS
    assert all(count >= 3 for count in counts.values())
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        prompt = item["question_text"].removesuffix(DECIMAL_INSTRUCTION)
        checked = cases[skill, prompt]
        assert checked.result == checked.checked
        assert item["answer"] == numeric_key(checked.checked)
        assert item["key_receipt"] == {"method": checked.method, "value": str(checked.checked)}
        key = Decimal(item["answer"])
        if "." in item["answer"]:
            places = len(item["answer"].split(".")[1])
            step = Decimal(1).scaleb(-places)
            expected_tolerance = step / 2
        else:
            step = Decimal(1)
            expected_tolerance = Decimal(0)
        tolerance = Decimal(str(item["tolerance"]))
        assert tolerance == expected_tolerance
        assert abs((key + step) - key) > tolerance
        assert abs((key - step) - key) > tolerance


def test_generator_seed_is_deterministic():
    assert family.generate(17) == family.generate(17)
