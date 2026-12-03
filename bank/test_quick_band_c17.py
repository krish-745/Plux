import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c17.gen import FAMILY, generate


EXPECTED = {"nat_dhcp", "nested_quantifiers", "network_edge_core", "normal_forms_1nf_3nf",
            "open_addressing", "osi_tcpip_layers", "page_replacement", "page_table_structures"}


def test_three_exact_hard_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == 24
    assert len({item["question_text"] for item in items}) == 24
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
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_exact_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer, tolerance = float(item["answer"]), item["tolerance"]
        assert abs(answer - answer) <= tolerance
        assert abs(answer - (answer + 1)) > tolerance
        assert abs(answer - (answer - 1)) > tolerance


def test_representative_hand_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c17_nat_dhcp_01"] == "3"
    assert answers["g_quick_band_c17_open_addressing_01"] == "5"
