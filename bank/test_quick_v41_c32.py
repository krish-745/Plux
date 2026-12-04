import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.families.quick_v41_c32.gen import FAMILY, generate
from kg.gates.g1_shape import check as g1


OUT = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"


def test_chunk32_items_have_independent_keys_and_exact_tolerances():
    items = generate()
    assert len(items) == 9
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "x_weights_and_biases": 3,
        "x_write_through": 3,
        "x_zero_few_shot": 3,
    }
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        places_match = re.search(r"rounded to (\d+) decimal place", item["question_text"])
        places = int(places_match.group(1)) if places_match else 0
        step = Fraction(1, 10**places)
        tolerance = Fraction(str(item["tolerance"]))
        assert tolerance == (step / 2 if places else 0), item["id"]
        key = Fraction(item["answer"])
        for response in (key - step, key + step):
            assert abs(response - key) > tolerance, item["id"]
        assert item["key_receipt"]["value"] == item["answer"].rstrip("0").rstrip(".") if "." in item["answer"] else item["key_receipt"]["value"] == item["answer"]
        assert not g1({**item, "kind": "question", "source": "generated"}, item), item["id"]


def test_packaged_output_matches_generated_items():
    items = generate()
    with OUT.open(encoding="utf-8") as stream:
        packaged = [json.loads(line) for line in stream if line.strip()]
    assert packaged == items
