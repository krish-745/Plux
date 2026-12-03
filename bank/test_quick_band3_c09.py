import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c09.gen import FAMILY, generate


EXPECTED = {
    ("graph_colouring", "medium"), ("hamming_code", "medium"),
    ("hardwired_control", "medium"), ("hardwired_control", "hard"),
    ("hidden_terminal_rts_cts", "medium"), ("instruction_selection", "medium"),
    ("kuratowski_wagner", "medium"), ("lattices_fixpoints", "medium"),
}


def test_pair_coverage_rows_receipts_and_band_contract():
    items = generate(seed=0)
    counts = Counter((item["tests"][0]["skill"], "hard" if item["difficulty_raw"] == 12 else "medium")
                     for item in items)
    assert counts == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == (12 if item["id"].endswith("_hard_01") or "_hard_" in item["id"] else 8)
        part = 3 if item["difficulty_raw"] == 12 else 2
        assert item["difficulty_parts"] == {"concepts": part, "length": part, "insight": part, "calculation": part}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}


def test_generated_rows_match_stored_and_exact_integer_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = int(item["answer"])
        assert abs(answer - answer) <= item["tolerance"]
        assert not abs((answer - 1) - answer) <= item["tolerance"]
        assert not abs((answer + 1) - answer) <= item["tolerance"]


def test_hand_check_representative_outputs():
    items = generate(seed=0)
    answers = {item["id"]: item["answer"] for item in items}
    assert answers["g_quick_band3_c09_graph_colouring_medium_01"] == "3"
    assert answers["g_quick_band3_c09_hamming_code_medium_01"] == "3"
    assert answers["g_quick_band3_c09_hamming_code_medium_03"] == "7"
    assert [answers[f"g_quick_band3_c09_hardwired_control_medium_{i:02d}"] for i in range(1, 4)] == ["67", "96", "63"]
    assert [answers[f"g_quick_band3_c09_hardwired_control_hard_{i:02d}"] for i in range(1, 4)] == ["75", "100", "86"]
    assert [answers[f"g_quick_band3_c09_hidden_terminal_rts_cts_medium_{i:02d}"] for i in range(1, 4)] == ["1", "1", "2"]
    for item in items:
        if item["tests"][0]["skill"] == "hardwired_control":
            assert "F0 asserts PCout" in item["question_text"]
            assert "until PC reaches HALT" in item["question_text"]
            assert "assertion counts" not in item["question_text"]
        if item["tests"][0]["skill"] == "hidden_terminal_rts_cts":
            assert "Radio links are symmetric" in item["question_text"]
            assert "nodes that hear this CTS" not in item["question_text"]
