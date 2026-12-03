from collections import Counter
from fractions import Fraction
import json
import re
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v41_c26 import gen
from kg.gates.g1_shape import check as g1_check


def _places(item):
    match = re.search(r"rounded to (\d+) decimal places?", item["question_text"])
    return int(match.group(1)) if match else 0


def _unit_in_last_place(places):
    return Fraction(1, 10 ** places) if places else Fraction(1)


def test_all_items_match_independent_checks_and_pass_g1():
    output = Path(__file__).parent / "out" / "quick_v41_c26.jsonl"
    items = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert items == gen.generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["skill"] for item in items) == {unit: 3 for unit in gen.BUILDERS}
    for item in items:
        unit = item["skill"]
        index = int(item["id"].rsplit("_", 1)[1]) - 1
        inputs = gen.CASES[unit][index][0]
        builder, independent, places = gen.BUILDERS[unit]
        expected = gen._round_half_up(independent(inputs), places)
        assert builder(inputs) == independent(inputs)
        assert item["answer"] == expected
        assert item["tests"] == [{"skill": unit, "w": 1.0}]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]
        assert _places(item) == places
        expected_tolerance = Fraction(0) if places == 0 else Fraction(1, 2 * 10 ** places)
        assert Fraction(str(item["tolerance"])) == expected_tolerance
        key = Fraction(item["answer"])
        adjacent = _unit_in_last_place(places)
        assert abs((key - adjacent) - key) > expected_tolerance
        assert abs((key + adjacent) - key) > expected_tolerance
        assert not check_item(item)
        assert not g1_check({**item, "kind": "question", "source": "generated"}, item)


def test_decimal_precision_controls_tolerance_for_integral_keys():
    items = gen.generate()
    responsive = [item for item in items if item["skill"] == "x_responsive_design"]
    assert any(Fraction(item["answer"]).denominator == 1 for item in responsive)
    for item in responsive:
        assert _places(item) == 1
        assert Fraction(str(item["tolerance"])) == Fraction(1, 20)
