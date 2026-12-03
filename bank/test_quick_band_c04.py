import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item
from bank.families.quick_band_c04.gen import FAMILY, generate


EXPECTED = {
    "bnf_syntax", "boolean_algebra_laws", "c_1d_arrays",
    "c_2d_array_pointer_indexing", "c_2d_arrays", "c_arrays_in_functions",
    "carry_lookahead_adder", "central_tendency_variability",
}


def test_every_missing_band_unit_has_three_numeric_hard_items():
    items = generate(seed=193)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 12
        assert band(item["difficulty_raw"]) == "hard"
        assert item["difficulty_parts"] == {
            "concepts": 3, "length": 3, "insight": 3, "calculation": 3
        }
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] == item["key_receipt"]["method"]
        assert int(item["answer"]) == item["answer_value"]
        assert item["hint"].keys() == {"nudge", "step"}
        assert item["solution"]


def test_stored_rows_match_generator_and_receipts_are_independent():
    items = generate(seed=193)
    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        assert item["key_receipt"]["method"] != ""
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)
