import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.families.quick_v41_c23 import gen
from kg.gates.g1_shape import check as g1


OUT = Path(__file__).parent / "out" / "quick_v41_c23.jsonl"


def test_items_match_independent_calculations_and_g1():
    cases = gen.build_cases()
    items = gen.generate()
    assert len(items) == len(cases) == 15
    assert all(case.result == case.checked for case in cases)
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "x_osi_model": 3,
        "x_parking_lot": 3,
        "x_password_hashing": 3,
        "x_performance_and_a11y_aria": 3,
        "x_policy_gradients": 3,
    }
    for item, case in zip(items, cases, strict=True):
        assert Decimal(item["answer"]) == Decimal(f"{case.checked:.{case.precision}f}")
        expected_tolerance = 0 if case.precision == 0 else 0.5 * 10 ** -case.precision
        assert item["tolerance"] == expected_tolerance
        if case.precision == 0:
            assert "." not in item["answer"]
            assert "Give an integer" in item["question_text"]
        assert abs(float(item["answer"]) - float(case.checked)) <= item["tolerance"]
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_adjacent_hundredths_fail_requested_precision_tolerance():
    for item in gen.generate():
        key = Decimal(item["answer"])
        places = len(item["answer"].partition(".")[2])
        unit = Decimal(1).scaleb(-places)
        tolerance = Decimal(str(item["tolerance"]))
        assert abs((key - unit) - key) > tolerance
        assert abs((key + unit) - key) > tolerance


def test_generated_jsonl_matches_generator():
    generated = [json.loads(line) for line in OUT.read_text().splitlines()]
    assert generated == sorted(gen.generate(), key=lambda item: item["id"])
