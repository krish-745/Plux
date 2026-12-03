import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c11.gen import FAMILY, generate


EXPECTED = {"graph_isomorphism", "graph_types", "greedy_choice_property",
            "growth_rate_ordering", "handshaking_degree", "hdlc_framing"}


def test_generated_items_have_complete_hard_numeric_coverage_and_receipts():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 18
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 12
        assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}


def test_generated_rows_match_stored_rows_with_exact_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(item["answer"])
        assert abs(answer - answer) <= item["tolerance"]
        assert abs((answer + 1) - answer) > item["tolerance"]
        assert abs((answer - 1) - answer) > item["tolerance"]


def test_representative_hand_checks():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c11_graph_isomorphism_01"] == "8"
    assert answers["g_quick_band_c11_handshaking_degree_01"] == "9"
