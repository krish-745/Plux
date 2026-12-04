import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.families.quick_v42_c46 import gen


EXPECTED = set(gen.BUILDERS)


def test_generated_items_have_independent_numeric_keys_and_tight_tolerances():
    items = gen.generate()
    assert len(items) >= 3 * len(EXPECTED)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 6)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert item["format"] == "numeric"
        key = Fraction(item["answer"])
        checked = Fraction(item["key_receipt"]["value"])
        tolerance = Fraction(str(item["tolerance"]))
        assert abs(key - checked) <= tolerance
        places = len(item["answer"].partition(".")[2]) if "." in item["answer"] else 0
        ulp = Fraction(1, 10 ** places)
        assert tolerance == (ulp / 2 if places else 0)
        assert abs((key - ulp) - key) > tolerance
        assert abs((key + ulp) - key) > tolerance


def test_packaged_items_have_expected_coverage_and_reject_adjacent_values():
    path = Path(__file__).parent / "out" / f"{gen.FAMILY}.jsonl"
    items = [json.loads(line) for line in path.read_text().splitlines() if line]
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 6)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert item["format"] == "numeric"
        key = Fraction(item["answer"])
        tolerance = Fraction(str(item["tolerance"]))
        places = len(item["answer"].partition(".")[2]) if "." in item["answer"] else 0
        ulp = Fraction(1, 10 ** places)
        assert tolerance == (ulp / 2 if places else 0)
        assert abs((key - ulp) - key) > tolerance
        assert abs((key + ulp) - key) > tolerance
