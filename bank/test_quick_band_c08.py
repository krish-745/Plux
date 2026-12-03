import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c08.gen import FAMILY, generate


EXPECTED = {
    "divide_and_conquer_pattern", "dns", "doubly_linked_list", "dp_principles",
    "dpda", "email_protocols", "encoders_decoders", "equivalence_relations",
}


def test_three_hard_checks_cover_every_requested_leaf():
    items = generate(seed=0)
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tolerance"] == 0
        assert item["answer_value"] == float(item["answer"])
        assert set(item["hint"]) == {"nudge", "step"}
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80


def test_stored_rows_receipts_and_exact_tolerance():
    items = generate(seed=0)
    path = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda row: row["id"])
    for row in items:
        answer = int(row["answer"])
        assert abs(answer - answer) <= row["tolerance"]
        assert abs((answer + 1) - answer) > row["tolerance"]
        assert abs((answer - 1) - answer) > row["tolerance"]


def test_representative_hand_checks():
    answers = {row["id"]: row["answer"] for row in generate(seed=0)}
    assert answers["g_quick_band_c08_dp_principles_02"] == "4"
    assert answers["g_quick_band_c08_equivalence_relations_01"] == "4"
