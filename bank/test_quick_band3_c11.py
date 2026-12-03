"""Focused coverage and receipt checks for T193 chunk 11."""

import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item
from bank.families.quick_band3_c11.gen import FAMILY, generate


OUT = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
EXPECTED = {
    ("mapping_reductions", "medium"), ("mapping_reductions", "hard"),
    ("matrix_of_linear_map", "medium"), ("menger_theorem", "medium"),
    ("microprogrammed_control", "medium"), ("microprogrammed_control", "hard"),
    ("mips_arithmetic_memory", "medium"), ("mips_branches_procedures", "medium"),
}


def test_generated_rows_match_stored_rows_and_have_independent_receipts():
    generated = generate(seed=0)
    stored = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert stored == sorted(generated, key=lambda item: item["id"])
    assert len(stored) == 24
    assert len({item["id"] for item in stored}) == len(stored)
    assert len({item["question_text"] for item in stored}) == len(stored)
    for item in stored:
        assert check_item(item) == []
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert item["tolerance"] == 0
        assert item["answer"] == str(int(item["answer"]))


def test_every_requested_unit_band_pair_has_three_distinct_items_at_target_raw():
    items = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    counts = Counter((test["skill"], band(item["difficulty_raw"]))
                     for item in items for test in item["tests"])
    assert set(counts) == EXPECTED
    assert all(counts[pair] == 3 for pair in EXPECTED)
    for item in items:
        target = 12 if band(item["difficulty_raw"]) == "hard" else 8
        assert item["difficulty_raw"] == target
        assert sum(item["difficulty_parts"].values()) == target


def test_seed_is_deterministic_and_positional():
    assert generate(0) == generate(seed=0)


def test_hard_reductions_use_piecewise_iff_and_inverse_image_receipts():
    items = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    hard = [item for item in items if item["tests"][0]["skill"] == "mapping_reductions"
            and band(item["difficulty_raw"]) == "hard"]
    assert len(hard) == 3
    for item in hard:
        assert "candidate source instances" in item["question_text"]
        assert "iff" in item["question_text"]
        assert "finite C-oracle" in item["question_text"]
        assert "inverse image" in item["key_receipt"]["method"]


def test_menger_graphs_and_stateful_microcode_are_explicit():
    items = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    menger = [item for item in items if item["tests"][0]["skill"] == "menger_theorem"]
    assert len(menger) == 3
    assert all("exactly these edges" in item["question_text"]
               and "complete simple s-to-t path set" in item["question_text"]
               and "max flow" in item["key_receipt"]["method"] for item in menger)
    micro = [item for item in items if item["tests"][0]["skill"] == "microprogrammed_control"
             and band(item["difficulty_raw"]) == "hard"]
    assert len(micro) == 3
    assert all("test-after-action" in item["question_text"]
               and "memory checksum M=" in item["question_text"]
               and "branch" in item["solution"] for item in micro)


def test_mips_procedure_items_preserve_o32_stack_alignment():
    items = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    mips = [item for item in items if item["tests"][0]["skill"] == "mips_branches_procedures"]
    assert len(mips) == 3
    for item in mips:
        prompt = item["question_text"]
        assert "MIPS O32" in prompt and "0x7FFFEFF8" in prompt
        assert "addi $sp,$sp,-8" in prompt and "addi $sp,$sp,8" in prompt
