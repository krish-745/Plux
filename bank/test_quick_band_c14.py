import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c14.gen import FAMILY, generate

EXPECTED = {"linear_search", "link_state_routing", "linked_queue", "liveness_analysis",
            "ll1_parsing", "local_optimizations", "logic_gates", "logical_physical_addresses"}


def test_three_hard_exact_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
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
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80


def test_generated_rows_match_stored_rows_and_integer_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer, tolerance = int(item["answer"]), item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_hand_calculations():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c14_linear_search_01"] == "5"
    assert answers["g_quick_band_c14_link_state_routing_01"] == "10"
    assert answers["g_quick_band_c14_logical_physical_addresses_01"] == "2486"
