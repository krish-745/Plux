from collections import Counter
from decimal import Decimal

from bank.families.quick_v41_c10 import gen
from kg.gates.g1_shape import check as production_g1


def test_numeric_items_match_independent_checks_and_reject_adjacent_values():
    items = gen.generate()
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)

    for skill in gen.UNITS:
        for (data, prompt), item in zip(gen.CASES[skill], [i for i in items if i["tests"][0]["skill"] == skill], strict=True):
            computed = gen.BUILDERS[skill](data)
            checked = gen._independent_check(skill, data)
            key = Decimal(item["answer"])
            assert computed == checked == key
            assert item["question_text"] == prompt
            assert item["format"] == "numeric"
            assert item["tests"] == [{"skill": skill, "w": 1.0}]
            assert len(item["hint"]) == 2
            assert item["hint"]["nudge"] != "Identify the quantity that the question asks you to count or compute."
            assert item["hint"]["step"] != "Translate each stated operation into arithmetic, and apply rounding only where the prompt specifies it."
            assert item["solution"].startswith(("Input-to-hidden", "The supported", "The recipes", "Discount:", "Each parcel", "Divide", "Duration:", "Basic sequential composition"))
            assert item["tolerance"] == (0.005 if isinstance(computed, Decimal) else 0)
            step = Decimal("0.01") if isinstance(computed, Decimal) else Decimal(1)
            tolerance = Decimal(str(item["tolerance"]))
            assert abs((key - step) - key) > tolerance
            assert abs((key + step) - key) > tolerance
            assert not production_g1({**item, "kind": "question", "source": "generated"}, item)
