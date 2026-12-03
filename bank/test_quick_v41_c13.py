from collections import Counter
from decimal import Decimal
from fractions import Fraction

from bank.families.quick_v41_c13 import gen
from bank.common import check_item
from kg.gates.g1_shape import check as g1_check


def test_items_have_independent_numeric_keys_and_tight_tolerances():
    items = gen.generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "x_explainability_lime": 3,
        "x_explainability_shap": 3,
        "x_feature_pipeline": 3,
        "x_feature_stores_feast": 3,
        "x_fine_tuning_dpo": 3,
        "x_fine_tuning_rlhf": 3,
        "x_fine_tuning_sft": 3,
        "x_fraud_detection": 3,
    }

    for item, result, checked, places in gen.CASES:
        assert item["format"] == "numeric"
        assert item["checked_by"] == item["key_receipt"]["method"]
        assert not check_item(item)
        assert not g1_check({**item, "kind": "question", "source": "generated"}, {"answer": item["answer"]})
        assert item["hint"]["step"] != "Apply the stated arithmetic to the supplied values, then check the units."
        assert item["hint"]["step"].startswith(item["solution"].split(" The result is", 1)[0])
        assert item["answer"] == (f"{float(result):.{places}f}" if places else str(int(result)))
        key = Decimal(item["answer"])
        independent = Decimal(str(checked.numerator)) / Decimal(str(checked.denominator)) if isinstance(checked, Fraction) else Decimal(str(checked))
        expected_tolerance = Decimal("0") if not places else Decimal(1).scaleb(-places) / 2
        assert Decimal(str(item["tolerance"])) == expected_tolerance
        assert abs(key - independent) <= expected_tolerance
        step = Decimal(1).scaleb(-places)
        assert abs((key - step) - independent) > expected_tolerance
        assert abs((key + step) - independent) > expected_tolerance
        assert item["key_receipt"]["value"] == str(checked)
