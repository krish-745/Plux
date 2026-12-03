import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c13.gen import FAMILY, generate


EXPECTED = {
    "ipc", "ipv4_subnetting_cidr", "kruskal_mst", "lan_ethernet_switching",
    "level_order_traversal", "lexer_conflict_resolution", "lexer_from_automata",
    "limit_epsilon_delta",
}


def test_three_hard_checks_cover_every_requested_skill():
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
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(Fraction(item["answer"])) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_exact_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(Fraction(item["answer"]))
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_hand_checked_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c13_ipv4_subnetting_cidr_01"] == "62"
    assert answers["g_quick_band_c13_kruskal_mst_01"] == "14"
    assert answers["g_quick_band_c13_limit_epsilon_delta_01"] == "4"
