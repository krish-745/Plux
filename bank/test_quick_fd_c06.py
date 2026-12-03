import json
from collections import Counter
from pathlib import Path

import pytest

from bank.common import band, check_item, write_items
from bank.families.quick_fd_c06.gen import FAMILY, SKILLS, _receipt_from_observations, generate


def test_medium_and_hard_bands_cover_each_exact_design_leaf():
    items = generate(seed=0)
    counts = Counter((item["tests"][0]["skill"], band(item["difficulty_raw"])) for item in items)
    assert len(items) == 24
    assert set(counts) == {(skill, level) for skill in SKILLS for level in ("medium", "hard")}
    assert all(counts[(skill, level)] == 3 for skill in SKILLS for level in ("medium", "hard"))
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)


def test_rows_have_exact_keys_independent_receipts_and_valid_shape():
    for item in generate(seed=0):
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tolerance"] == 0
        assert item["answer"] == str(int(item["answer"]))
        assert item["answer_value"] == int(item["answer"])
        assert item["difficulty_raw"] in (8, 12)
        score = 2 if item["difficulty_raw"] == 8 else 3
        assert item["difficulty_parts"] == {
            "concepts": score, "length": score, "insight": score, "calculation": score,
        }
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 2)[0], "w": 1.0}]
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80
        assert item["hint"]["nudge"] != item["hint"]["step"]


def test_generated_rows_match_stored_rows_and_keys_reject_neighbor_integers():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_writer_is_byte_deterministic():
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    before = output.read_bytes()
    write_items(FAMILY, generate(seed=0))
    assert output.read_bytes() == before


def test_seed_is_positional_and_only_zero_is_supported():
    assert generate(0) == generate(seed=0)
    with pytest.raises(ValueError, match="seed=0"):
        generate(1)


def test_trace_receipts_check_order_and_subscription_approval():
    assert _receipt_from_observations(
        "payment_timeout", ("disclosed", "checked_no_charge", "retry", "check_possible")
    ) == 0
    assert _receipt_from_observations(
        "payment_timeout", ("disclosed", "retry", "checked_no_charge", "check_possible")
    ) == 1
    items = {item["id"]: item for item in generate(seed=0)}
    close = items["g_quick_fd_c06_des_conversation_design_hard_02"]
    assert close["answer"] == "1"
    assert "Approval is received before closure" in close["solution"]
