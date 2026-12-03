import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.families.quick_v41_c17 import gen
from kg.gates.g1_shape import check


def test_chunk_items_have_independent_numeric_keys_and_strict_boundaries():
    items = gen.generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)
    for item in items:
        unit = item["tests"][0]["skill"]
        suffix = item["id"].rsplit("_", 1)[1]
        variant = int(suffix) - 1
        case = gen.build(unit, variant)
        assert case.result == case.checked
        places_match = re.search(r"rounded to (\d+) places\.$", item["question_text"])
        places = int(places_match[1]) if places_match else 0
        step = Fraction(1, 10**places)
        key = Fraction(item["answer"])
        assert key == Fraction(f"{float(case.result):.{places}f}") if places else key == case.result
        assert item["tolerance"] == (float(step / 2) if places else 0)
        assert abs(key - step - key) > Fraction(str(item["tolerance"]))
        assert abs(key + step - key) > Fraction(str(item["tolerance"]))
        assert item["solution"].strip()
        assert set(item["hint"]) == {"nudge", "step"}
        assert not check({**item, "kind": "question", "source": "generated"}, item)


def test_generated_jsonl_matches_and_has_explicit_decimal_precision():
    path = Path(__file__).parent / "out" / "quick_v41_c17.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == sorted(gen.generate(), key=lambda item: item["id"])
    for item in rows:
        places_match = re.search(r"rounded to (\d+) places\.$", item["question_text"])
        places = int(places_match[1]) if places_match else 0
        assert item["tolerance"] == (0.5 * 10**-places if places else 0)
