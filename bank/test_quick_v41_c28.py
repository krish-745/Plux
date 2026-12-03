import json
import re
from pathlib import Path
from fractions import Fraction

import pytest

from bank.families.quick_v41_c28.gen import FAMILY, SCENARIOS, make_items
from kg.gates.g1_shape import check as g1_check


def test_every_item_matches_independent_check_and_g1():
    items = make_items()
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    assert {item["tests"][0]["skill"] for item in items} == set(SCENARIOS)
    for item in items:
        key = Fraction(item["answer"])
        assert item["key_receipt"]["value"] == str(key)
        places_match = re.search(r"to (\d+) decimal places", item["question_text"])
        places = int(places_match[1]) if places_match else 0
        unit = Fraction(1, 10**places)
        tolerance = Fraction(str(item["tolerance"]))
        assert tolerance == (unit / 2 if places else 0)
        assert abs((key - unit) - key) > tolerance
        assert abs((key + unit) - key) > tolerance
        assert not g1_check({**item, "kind": "question", "source": "generated"}, item)


def test_each_covered_unit_has_three_numeric_items():
    items = make_items()
    for skill in SCENARIOS:
        assert sum(item["tests"][0]["skill"] == skill for item in items) == 3


def test_packaged_output_matches_generator():
    path = Path(__file__).resolve().parent / "out" / f"{FAMILY}.jsonl"
    packaged = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert packaged == make_items()
