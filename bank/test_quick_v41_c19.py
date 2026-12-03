from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from kg.gates.g1_shape import check

from bank.families.quick_v41_c19 import gen


def test_numeric_items_match_independent_calculations_and_g1():
    rows = gen._rows()
    items = gen.generate()
    assert len(items) == len(rows) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == Counter(
        {skill: 3 for skill in {row[0] for row in rows}}
    )
    assert len({item["question_text"] for item in items}) == len(items)

    for item, (skill, _prompt, _work, result, checked, _nudge, _step) in zip(items, rows, strict=True):
        assert skill == item["tests"][0]["skill"]
        assert abs(float(result) - float(checked)) <= 1e-12
        key = Fraction(item["answer"])
        places = 3 if ("rounded to 3 places" in item["question_text"] or
                       "rounded to 3 decimal places" in item["question_text"] or
                       "three decimal places" in item["question_text"]) else 0
        assert key == Fraction(f"{result:.{places}f}" if places else str(int(result)))
        unit = Fraction(1, 10**places)
        tolerance = Fraction(str(item["tolerance"]))
        assert tolerance == (unit / 2 if places else 0)
        assert abs(key - (key - unit)) > tolerance
        assert abs(key - (key + unit)) > tolerance
        assert not check({**item, "kind": "question", "source": "generated"}, item)


def test_explicit_decimal_precision_sets_tolerance_even_for_integral_key():
    item = gen.generate()[12]  # Alert indicator is integral but explicitly requested to 3 decimal places.
    assert item["answer"] == "1.000"
    assert item["answer_value"] == 1.0
    assert item["tolerance"] == 0.0005


def test_map_precision_is_preserved_in_key_and_tolerance():
    item = gen.generate()[3]
    assert "rounded to 3 decimal places" in item["question_text"]
    assert item["answer"] == "0.500"
    assert item["answer_value"] == 0.5
    assert item["tolerance"] == 0.0005


def test_packaged_jsonl_matches_generated_items():
    output = Path(__file__).parent / "out" / "quick_v41_c19.jsonl"
    packaged = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert packaged == gen.generate()
