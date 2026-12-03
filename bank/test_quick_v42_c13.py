import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v42_c13.gen import FAMILY, UNITS, build, generate


def test_generated_numeric_items_match_independent_checks_and_shape():
    items = generate()
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(UNITS, 3)
    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = build(skill, variant)
        assert Fraction(item["answer"]) == case["checked"] == case["answer"]
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["solution"]
        assert not check_item(item)


def test_each_numeric_tolerance_rejects_adjacent_integer_responses():
    for item in generate():
        key = Fraction(item["answer"])
        assert key.denominator == 1
        assert abs(key - 1 - key) > item["tolerance"]
        assert abs(key + 1 - key) > item["tolerance"]


def test_input_units_are_all_covered():
    # The chunk's requested units, fixed here so the test reads nothing outside the repo.
    assert set(UNITS) == {'er_weak_entities_specialization', 'extendible_hashing', 'er_relationships_cardinality', 'equivalence_relations', 'fermat_euler', 'error_detection', 'er_entities_attributes', 'er_to_relational'}
    assert FAMILY == "quick_v42_c13"


def test_committed_output_matches_generator():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
