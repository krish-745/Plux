import json
from pathlib import Path

from bank.common import band, check_item
from bank.families.quick_band_c29.gen import FAMILY, generate

OUT = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
SKILLS = {
    "bucket_sort", "c_compile_errors", "c_error_handling", "central_limit_theorem",
    "chromatic_polynomial", "closest_pair_of_points", "colouring_applications",
    "compiler_vs_interpreter",
}


def test_three_exact_medium_checks_per_requested_leaf():
    items = generate(seed=0)
    assert len(items) == 24
    assert {item["tests"][0]["skill"] for item in items} == SKILLS
    assert all(sum(item["tests"][0]["skill"] == skill for item in items) == 3 for skill in SKILLS)


def test_generated_rows_match_stored_rows_and_are_valid_unique():
    items = generate(0)
    stored = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert stored == items
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(not check_item(item) for item in items)


def test_independent_receipts_raw_band_and_exact_tolerance():
    items = generate(0)
    for item in items:
        assert item["key_receipt"]["value"] == item["answer"]
        assert band(item["difficulty_raw"]) == "medium"
        assert item["difficulty_raw"] == 8
        if item["tests"][0]["skill"] == "central_limit_theorem":
            assert item["tolerance"] == 0.00005
            assert len(item["answer"].split(".")[1]) == 4
        else:
            assert item["tolerance"] == 0
        assert sum(item["difficulty_parts"].values()) == 8
    expected = {
        "bucket_sort": [4, 6, 7],
        "c_compile_errors": [1, 2, 1],
        "c_error_handling": [2, 0, 1],
        "central_limit_theorem": [0.1587, 0.2119, 0.0228],
        "chromatic_polynomial": [288, 8, 4],
        "closest_pair_of_points": [8, 2, 2],
        "colouring_applications": [2, 3, 2],
        "compiler_vs_interpreter": [45, 96, 58],
    }
    for skill, answers in expected.items():
        actual = [float(item["answer"]) for item in items if item["tests"][0]["skill"] == skill]
        assert actual == answers


def test_clt_stems_and_independent_tail_receipts():
    items = [item for item in generate(0) if item["tests"][0]["skill"] == "central_limit_theorem"]
    assert [item["answer"] for item in items] == ["0.1587", "0.2119", "0.0228"]
    assert all("rounded to 4 decimal places" in item["question_text"] for item in items)
    assert all(item["key_receipt"]["method"] == "independent: normal tail via erfc and Simpson integration" for item in items)


def test_diagnostic_and_cleanup_questions_use_context():
    items = generate(0)
    diagnostics = [item for item in items if item["tests"][0]["skill"] == "c_compile_errors"]
    cleanup = [item for item in items if item["tests"][0]["skill"] == "c_error_handling"]
    assert all(": error:" in item["question_text"] and ": warning:" in item["question_text"] for item in diagnostics)
    assert all("cleanup label" in item["question_text"] and "not run" in item["question_text"] for item in cleanup)
