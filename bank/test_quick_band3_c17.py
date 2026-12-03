import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c17.gen import FAMILY, generate


EXPECTED = {
    "values_types",
    "vector_space_axioms",
    "very_busy_expressions",
    "von_neumann_components",
    "x_analytical_reasoning",
    "x_concurrency_multithreading",
    "x_er_modelling",
    "x_exchange_argument",
}


def test_three_exact_medium_checks_cover_each_requested_unit_band():
    items = generate(seed=0)
    assert Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items) == {
        (unit, 8): 3 for unit in EXPECTED
    }
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {
            "concepts": 2, "length": 2, "insight": 2, "calculation": 2,
        }
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        skill = item["tests"][0]["skill"]
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert item["id"].startswith(f"g_{FAMILY}_{skill}_")


def test_generated_rows_match_stored_rows_and_integer_tolerance():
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


def test_representative_hand_calculations():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c17_values_types_01"] == "36"
    assert answers["g_quick_band3_c17_vector_space_axioms_01"] == "1"
    assert answers["g_quick_band3_c17_very_busy_expressions_01"] == "1"
    assert answers["g_quick_band3_c17_von_neumann_components_01"] == "10"
    assert answers["g_quick_band3_c17_x_concurrency_multithreading_01"] == "28"
    assert answers["g_quick_band3_c17_x_er_modelling_01"] == "21"
    assert answers["g_quick_band3_c17_x_exchange_argument_01"] == "3"
