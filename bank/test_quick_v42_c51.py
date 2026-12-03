from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from bank.families.quick_v42_c51 import gen


def test_all_keys_match_independent_checks_and_units_have_three_items():
    items = gen.generate()
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        unit: 3 for unit in gen.UNITS
    }
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert item["format"] == "numeric"
        assert item["source_kind"] == "generated"
        assert not item["needs_figure"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert all(item["hint"].values())
        exact = Fraction(item["key_receipt"]["value"])
        if "." in item["answer"]:
            rounded = (Decimal(exact.numerator) / Decimal(exact.denominator)).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
            assert rounded == Decimal(item["answer"])
        else:
            assert exact == Fraction(item["answer"])


def test_numeric_tolerances_reject_both_adjacent_responses():
    for item in gen.generate():
        key = Decimal(item["answer"])
        step = Decimal("0.001") if "." in item["answer"] else Decimal(1)
        tolerance = Decimal(str(item["tolerance"]))
        assert tolerance == (step / 2 if "." in item["answer"] else Decimal(0))
        assert abs((key - step) - key) > tolerance
        assert abs((key + step) - key) > tolerance


def test_each_item_has_unique_id_and_numeric_answer():
    items = gen.generate()
    assert len({item["id"] for item in items}) == len(items)
    assert all(Decimal(item["answer"]) == Decimal(str(item["answer_value"]))
               for item in items)
