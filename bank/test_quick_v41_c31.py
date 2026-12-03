from collections import Counter
from decimal import Decimal
from fractions import Fraction
import re

from bank.common import check_item
from kg.gates.g1_shape import check

from bank.families.quick_v41_c31 import gen


def test_all_items_have_independent_numeric_checks_and_pass_production_g1():
    items = gen.generate()
    assert len(items) == 15
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 3 for skill in gen.BUILDERS
    }

    for skill, builder in gen.BUILDERS.items():
        cases = builder()
        skill_items = [item for item in items if item["tests"][0]["skill"] == skill]
        assert len(cases) == len(skill_items) == 3
        for case, item in zip(cases, skill_items, strict=True):
            assert case.result == case.checked
            assert abs(Fraction(item["answer"]) - case.checked) <= Fraction(item["tolerance"]).limit_denominator(10**12)
            assert item["format"] == "numeric"
            assert item["hint"].keys() == {"nudge", "step"}
            assert item["solution"] and item["hint"]["nudge"] and item["hint"]["step"]
            assert not check_item(item)
            assert not check({**item, "kind": "question", "source": "generated"}, item)


def test_tolerances_follow_requested_decimal_places_and_reject_adjacent_units():
    for item in gen.generate():
        match = re.search(r"rounded to (\d+) places", item["question_text"], re.IGNORECASE)
        places = int(match.group(1)) if match else 0
        step = Fraction(1, 10**places)
        key = Fraction(item["answer"])
        tolerance = Fraction(str(item["tolerance"]))
        assert tolerance == (step / 2 if places else 0), item["id"]
        assert (key / step).denominator == 1, item["id"]
        for adjacent in (key - step, key + step):
            assert abs(adjacent - key) > tolerance, item["id"]

    integral_rounded = next(
        item for item in gen.generate()
        if "." in item["answer"] and Fraction(item["answer"]).denominator == 1
    )
    assert integral_rounded["answer"] == "32768.00"
    assert integral_rounded["tolerance"] == 0.005


def test_numeric_only_visualization_units_are_reported_as_uncheckable():
    assert set(gen.SKIPPED) == {
        "x_visualization_matplotlib",
        "x_visualization_plotly",
        "x_visualization_seaborn",
    }
