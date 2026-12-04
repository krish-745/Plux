import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c01.gen import FAMILY, generate


UNITS = {
    "activity_selection", "adders_subtractors", "addressing_modes", "adjacency_list",
    "adjacency_matrix", "assembly_basics", "backup_recovery", "basis_dimension",
}


def test_generated_items_match_stored_rows_and_have_independent_receipts():
    items = generate(seed=17)
    assert items == generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(UNITS, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {
            "concepts": 3, "length": 3, "insight": 3, "calculation": 3,
        }
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert int(item["answer"]) == item["answer_value"]
        assert item["checked_by"] == item["key_receipt"]["method"]
        assert item["hint"].keys() == {"nudge", "step"}
        assert all(item["hint"][rung].strip() for rung in ("nudge", "step"))

    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])


def test_exact_tolerance_accepts_only_the_integer_key():
    for item in generate():
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)
