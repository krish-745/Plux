import json
import math
from itertools import product
from pathlib import Path

import pytest

from bank.common import check_item
from bank.families.quick_v42_c12.gen import generate


def test_generated_numeric_items_have_independent_receipts_and_valid_shape():
    items = generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(not check_item(item) for item in items)
    assert {item["tests"][0]["skill"] for item in items} == {
        "doubly_linked_list", "dpda", "ds_classification", "ds_population_sample",
        "edge_colouring", "email_protocols", "entailment_model_checking", "entropy_information",
    }
    output = Path(__file__).parent / "out" / "quick_v42_c12.jsonl"
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["tolerance"] == (0 if "." not in item["answer"] else 0.00005)
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80
        assert item["solution"] and item["source_kind"] == "generated" and not item["needs_figure"]
    # Independent recomputation from each stem's parameters and finite enumerations.
    expected = {
        "doubly_linked_list": [len(fields) for fields in [("L.next", "R.prev", "X.prev", "X.next")] * 3],
        "dpda": [sum(1 for _ in product(range(s), range(a + 1), range(t))) for s, a, t in [(2, 3, 2), (3, 2, 3), (4, 3, 2)]],
        "ds_classification": [sum(1 for a in range(k) for b in range(k) if a < b) for k in (4, 6, 8)],
        "ds_population_sample": [100 * (N - n) / (n * (N - 1)) for N, n in ((100, 25), (200, 50), (120, 30))],
        "edge_colouring": [max(m, n) for m, n in ((3, 5), (4, 7), (6, 6))],
        "email_protocols": [sum(ports) for ports in ((25, 110, 143), (587, 995, 993), (465, 110, 993))],
        "entailment_model_checking": [sum(1 for bits in product((0, 1), repeat=n) if any(bits)) for n in (3, 4, 5)],
        "entropy_information": [-(a/(a+b))*math.log2(a/(a+b))-(b/(a+b))*math.log2(b/(a+b)) for a, b in ((1, 1), (1, 3), (3, 5))],
    }
    for skill, values in expected.items():
        actual = [float(item["answer"]) for item in items if item["tests"][0]["skill"] == skill]
        if skill in {"ds_population_sample", "entropy_information"}:
            values = [float(f"{value:.4f}") for value in values]
        assert actual == values


@pytest.mark.parametrize("skill", [
    "doubly_linked_list", "dpda", "ds_classification", "ds_population_sample",
    "edge_colouring", "email_protocols", "entailment_model_checking", "entropy_information",
])
def test_every_unit_has_at_least_three_numeric_items(skill):
    assert sum(item["tests"][0]["skill"] == skill for item in generate()) >= 3
