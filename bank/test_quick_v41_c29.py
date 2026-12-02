from collections import Counter
from decimal import Decimal
import re

from bank.common import check_item
from bank.families.quick_v41_c29 import gen
from kg.gates.g1_shape import check as g1


UNITS = {
    "x_statistics_questions",
    "x_structured_outputs",
    "x_supervised_learning_svm",
    "x_symmetric_asymmetric_encryption",
    "x_t_sne",
    "x_testing_e2e",
    "x_testing_mocking",
}


def test_all_generated_items_have_independent_receipts_and_pass_g1():
    items = gen.generate()
    assert len(items) == 21
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(UNITS, 3)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert item["format"] == "numeric"
        assert item["source_kind"] == "generated"
        assert item["tests"] == [{"skill": item["tests"][0]["skill"], "w": 1.0}]
        places = int(re.search(r"rounded to (\d+) decimal places?\.$", item["question_text"])[1]) \
            if "rounded to " in item["question_text"] else 0
        quantum = Decimal(1).scaleb(-places)
        assert Decimal(item["key_receipt"]["value"]).quantize(quantum) == Decimal(item["answer"])
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_tolerances_match_requested_precision_and_reject_adjacent_values():
    for item in gen.generate():
        match = re.search(r"rounded to (\d+) decimal places?\.$", item["question_text"])
        places = int(match.group(1)) if match else 0
        step = Decimal(1).scaleb(-places)
        key = Decimal(item["answer"])
        expected_tolerance = step / 2 if places else Decimal(0)
        assert Decimal(str(item["tolerance"])) == expected_tolerance
        assert (key / step) == (key / step).to_integral_value()
        assert abs((key - step) - key) > expected_tolerance
        assert abs((key + step) - key) > expected_tolerance


def test_generator_validates_primary_computation_against_independent_check():
    # _items raises at generation time if any case's separately written check disagrees.
    assert gen.generate() == gen.generate()
