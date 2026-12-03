import json
from pathlib import Path

from bank.families.quick_band3_c16.gen import generate


OUT = Path(__file__).parent / "out" / "quick_band3_c16.jsonl"
UNITS = {
    "structural_induction_recursion", "subset_sum_recursive", "turing_machine_basics",
    "type_checking", "unification", "universal_tm", "unrestricted_grammars",
}


def test_generated_rows_match_stored_rows_and_have_medium_contract():
    generated = sorted(generate(seed=0), key=lambda item: item["id"])
    stored = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert generated == stored
    assert len(generated) == 21
    assert len({item["id"] for item in generated}) == 21
    assert len({item["question_text"] for item in generated}) == 21
    for item in generated:
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80
        assert item["solution"] and item["tests"]


def test_coverage_is_three_items_per_requested_unit_medium_pair():
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    coverage = {}
    for item in rows:
        assert len(item["tests"]) == 1
        key = (item["tests"][0]["skill"], "medium")
        coverage[key] = coverage.get(key, 0) + 1
    assert set(skill for skill, band in coverage) == UNITS
    assert set(coverage) == {(skill, "medium") for skill in UNITS}
    assert all(count == 3 for count in coverage.values())


def test_representative_hand_checks():
    rows = {item["id"]: item for item in generate(seed=0)}
    assert rows["g_quick_band3_c16_structural_induction_recursion_03"]["answer"] == "19"
    assert rows["g_quick_band3_c16_unrestricted_grammars_03"]["answer"] == "11"
    assert rows["g_quick_band3_c16_turing_machine_basics_01"]["answer"] == "5"
    assert rows["g_quick_band3_c16_universal_tm_03"]["answer"] == "7"
    assert [rows[f"g_quick_band3_c16_type_checking_{i:02d}"]["answer"] for i in (1, 2, 3)] == ["3", "4", "5"]
