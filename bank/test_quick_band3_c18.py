import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c18.gen import FAMILY, generate


EXPECTED = {
    "x_isolation_levels", "x_linux_and_shell_processes", "x_operating_systems_scheduling",
    "x_osi_model", "x_query_optimization", "x_spatial_reasoning", "x_write_through",
}


def test_three_medium_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 21
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        skill = item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0]
        assert item["tests"] == [{"skill": skill, "w": 1.0}]


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer, tolerance = float(item["answer"]), item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c18_x_isolation_levels_01"] == "45"
    assert answers["g_quick_band3_c18_x_osi_model_01"] == "2674"
    assert answers["g_quick_band3_c18_x_query_optimization_01"] == "60"
    assert answers["g_quick_band3_c18_x_write_through_01"] == "-12"
