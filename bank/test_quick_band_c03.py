import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item
from bank.families.quick_band_c03.gen import FAMILY, generate


EXPECTED = {
    "bcnf": [2, 2, 3],
    "bellman_ford": [5, 3, 0],
    "bfs": [3, 3, 4],
    "big_o": [5, 7, 7],
    "big_omega": [8, 6, 9],
    "big_theta": [7, 5, 8],
    "binary_arithmetic": [80, -90, -96],
    "binary_tree_representation": [19, 57, 22],
}


def test_generated_items_cover_hard_targets_with_independent_expected_receipts():
    items = generate(seed=0)
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == 24
    assert len({item["question_text"] for item in items}) == 24

    for skill, values in EXPECTED.items():
        actual = [int(item["answer"]) for item in items if item["tests"][0]["skill"] == skill]
        assert actual == values

    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert band(item["difficulty_raw"]) == "hard"
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["answer"] == item["key_receipt"]["value"]
        assert int(item["answer"]) == float(item["answer_value"])
        assert item["checked_by"] == item["key_receipt"]["method"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert all("the answer is" not in hint.lower() for hint in item["hint"].values())


def test_stored_rows_match_generator_and_exact_tolerance_rejects_neighbors():
    items = generate(seed=0)
    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        assert abs(answer - answer) <= tolerance
        assert abs(answer - (answer - 1)) > tolerance
        assert abs(answer - (answer + 1)) > tolerance
