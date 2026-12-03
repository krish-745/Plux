import json
from pathlib import Path

from bank.common import band
from bank.families.quick_band_c12.gen import generate


def test_generated_rows_match_stored_rows():
    path = Path(__file__).parent / "out" / "quick_band_c12.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines()]
    generated = generate(0)
    assert stored == sorted(generated, key=lambda row: row["id"])
    assert len(stored) == 24
    assert len({row["id"] for row in stored}) == len(stored)
    assert len({row["question_text"] for row in stored}) == len(stored)
    assert {row["tests"][0]["skill"] for row in stored} == {
        "heap_sort", "icmp", "inorder_traversal", "insertion_sort",
        "instruction_cycle", "integrity_constraints", "interrupts", "io_subsystem_design",
    }
    assert all(band(row["difficulty_raw"]) == "hard" for row in stored)
    assert all(row["difficulty_raw"] == 12 for row in stored)


def test_independent_receipts_and_numeric_tolerances():
    rows = generate(0)
    assert len({row["key_receipt"]["value"] for row in rows}) > 1
    for row in rows:
        assert row["key_receipt"]["method"].startswith("independent")
        assert row["key_receipt"]["value"] == row["answer"]
        assert row["tolerance"] == 0
        assert row["answer_value"] == float(row["answer"])
        assert row["hint"]["nudge"] and row["hint"]["step"]
