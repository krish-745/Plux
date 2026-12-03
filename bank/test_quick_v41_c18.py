import json
from collections import Counter
from fractions import Fraction

from bank.families.quick_v41_c18 import gen
from kg.gates.g1_shape import check as g1


def test_numeric_items_match_independent_calculation_and_g1():
    items = gen.generate()
    assert len(items) == 21
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "x_lr_scheduling": 3,
        "x_lstm_forecasting": 3,
        "x_mitigation_techniques": 3,
        "x_ml_fundamentals": 3,
        "x_ml_libraries_lightgbm": 3,
        "x_ml_libraries_xgboost": 3,
        "x_ml_pipelines": 3,
    }
    assert len({item["question_text"] for item in items}) == len(items)
    for item, case in zip(items, gen.CASES, strict=True):
        assert gen.calculate(case) == gen.independently_check(case)
        assert item["answer"] == gen.format_answer(gen.calculate(case), case["precision"])
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_decimal_precision_controls_tolerance_and_adjacent_keys_fail():
    for item, case in zip(gen.generate(), gen.CASES, strict=True):
        places = case["precision"]
        step = Fraction(1, 10**places)
        expected_tolerance = Fraction(0) if places == 0 else step / 2
        assert Fraction(str(item["tolerance"])) == expected_tolerance
        key = Fraction(item["answer"])
        assert (key / step).denominator == 1
        for adjacent in (key - step, key + step):
            assert abs(adjacent - key) > expected_tolerance
        if places and key.denominator == 1:
            assert item["answer"].endswith("0" * places)


def test_packaged_jsonl_matches_generated_items():
    path = gen.write_items(gen.FAMILY, gen.generate())
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == gen.generate()
