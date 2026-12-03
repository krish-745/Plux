import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c07.gen import FAMILY, generate


EXPECTED = {
    ("combinational_design_process", "medium"), ("combinational_design_process", "hard"),
    ("diagonalization_halting", "medium"), ("diagonalization_halting", "hard"),
    ("direct_contrapositive_proof", "medium"), ("directory_structure", "medium"),
    ("directory_structure", "hard"), ("dominators_loops", "medium"),
}


def test_three_exact_checks_cover_each_requested_unit_band():
    items = generate(seed=0)
    assert Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items) == {
        (skill, 8 if band == "medium" else 12): 3 for skill, band in EXPECTED
    }
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] in {8, 12}
        expected = 2 if item["difficulty_raw"] == 8 else 3
        assert item["difficulty_parts"] == dict.fromkeys(("concepts", "length", "insight", "calculation"), expected)
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 2)[0], "w": 1.0}]
        assert set(item["hint"]) == {"nudge", "step"}


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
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


def test_revised_circuit_self_reference_paths_and_counterexample_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    prompts = {item["id"]: item["question_text"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c07_combinational_design_process_hard_01"] == "3"
    assert "don't-care" in prompts["g_quick_band3_c07_combinational_design_process_hard_01"]
    assert answers["g_quick_band3_c07_diagonalization_halting_hard_01"] == "1"
    assert "self-referential" in prompts["g_quick_band3_c07_diagonalization_halting_hard_01"]
    assert answers["g_quick_band3_c07_directory_structure_hard_01"] == "4"
    assert "../current" in prompts["g_quick_band3_c07_directory_structure_hard_01"]
    assert answers["g_quick_band3_c07_direct_contrapositive_proof_medium_01"] == "15"
    assert answers["g_quick_band3_c07_dominators_loops_medium_03"] == "3"
