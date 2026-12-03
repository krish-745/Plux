import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band_c09.gen import FAMILY, generate


EXPECTED = {
    "er_entities_attributes", "er_relationships_cardinality", "er_to_relational",
    "er_weak_entities_specialization", "error_detection", "euler_hamilton_paths",
    "file_operations_access", "first_follow_sets",
}


def test_three_exact_hard_checks_cover_each_requested_leaf():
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
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = float(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_hand_checks():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band_c09_er_entities_attributes_02"] == "4"
    assert answers["g_quick_band_c09_error_detection_01"] == "7"
    assert answers["g_quick_band_c09_euler_hamilton_paths_01"] == "2"
    assert answers["g_quick_band_c09_file_operations_access_01"] == "4"
