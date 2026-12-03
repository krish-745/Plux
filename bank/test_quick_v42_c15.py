import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v42_c15.gen import CASES, generate


def test_numeric_items_match_independent_checks_and_production_shape():
    items = generate()
    assert len(items) == len(CASES)
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(item["format"] == "numeric" for item in items)
    assert all(item["tolerance"] == 0 for item in items)
    assert all(not check_item(item) for item in items)
    assert all(item["key_receipt"]["value"] == str(case[3]) == str(case[4])
               for item, case in zip(items, CASES, strict=True))
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert all(counts[skill] >= 3 for skill in counts)
    assert all(len(item["tests"]) == 1 and item["tests"][0]["w"] == 1.0 for item in items)
    assert all(set(item) == {"id", "family", "question_text", "source_kind", "needs_figure", "checked_by",
                             "key_receipt", "solution", "hint", "tests", "difficulty_parts", "difficulty_raw",
                             "format", "answer", "answer_value", "tolerance"} for item in items)


def test_adjacent_integer_answers_fail_tolerance_and_output_matches_generator():
    for item in generate():
        key = int(item["answer"])
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
    path = Path(__file__).resolve().parent / "out" / "quick_v42_c15.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == generate()
