import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c15.gen import FAMILY, generate


EXPECTED = {
    ("resolution_propositional", "medium"): 3,
    ("rice_theorem", "medium"): 3,
    ("rice_theorem", "hard"): 3,
    ("schema_design_practice", "medium"): 3,
    ("sequential_timing", "medium"): 3,
    ("sql_views", "medium"): 3,
    ("ssa_form", "medium"): 3,
    ("static_dynamic_typing", "medium"): 3,
}


def test_generation_coverage_receipts_and_difficulty():
    items = generate(seed=0)
    coverage = Counter((it["tests"][0]["skill"], "hard" if it["difficulty_raw"] == 12 else "medium") for it in items)
    assert coverage == EXPECTED
    assert len(items) == 24
    assert len({it["id"] for it in items}) == len(items)
    assert len({it["question_text"] for it in items}) == len(items)
    for it in items:
        assert not check_item(it)
        assert it["format"] == "numeric"
        assert it["answer"] == it["key_receipt"]["value"]
        assert it["checked_by"] != it["key_receipt"]["method"]
        assert float(it["answer"]) == it["answer_value"]
        assert it["hint"].keys() == {"nudge", "step"}
        assert it["tolerance"] == 0
        raw = 8 if coverage_key(it)[1] == "medium" else 12
        assert it["difficulty_raw"] == raw
        assert it["difficulty_parts"] == ({"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
                                            if raw == 8 else
                                            {"concepts": 3, "length": 3, "insight": 3, "calculation": 3})


def coverage_key(item):
    return item["tests"][0]["skill"], "hard" if item["difficulty_raw"] == 12 else "medium"


def test_generated_rows_match_stored_rows_and_tolerance():
    items = generate(seed=0)
    path = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    stored = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert stored == sorted(items, key=lambda it: it["id"])
    for item in items:
        answer = float(item["answer"])
        half_ulp = 0.5
        assert abs(answer - answer) <= item["tolerance"]
        assert abs((answer + half_ulp) - answer) > item["tolerance"]
        assert abs((answer - half_ulp) - answer) > item["tolerance"]


def test_hand_check_examples():
    answers = {it["id"]: it["answer"] for it in generate(seed=0)}
    assert answers["g_quick_band3_c15_schema_design_practice_medium_01"] == "4"
    assert answers["g_quick_band3_c15_sequential_timing_medium_02"] == "11"
    assert answers["g_quick_band3_c15_sql_views_medium_03"] == "2"
    assert answers["g_quick_band3_c15_rice_theorem_hard_01"] == "3"
    assert answers["g_quick_band3_c15_rice_theorem_hard_02"] == "4"
    assert answers["g_quick_band3_c15_rice_theorem_hard_03"] == "3"
    assert answers["g_quick_band3_c15_static_dynamic_typing_medium_01"] == "2"


def test_rice_witnesses_ssa_liveness_and_static_dynamic_contrast():
    items = {it["id"]: it for it in generate(seed=0)}
    for number in (1, 2, 3):
        prompt = items[f"g_quick_band3_c15_rice_theorem_hard_{number:02d}"]["question_text"]
        assert "equivalent" in prompt and "truth bits" in prompt.lower()
    ssa = items["g_quick_band3_c15_ssa_form_medium_01"]["question_text"]
    assert "J reads x, so x is live-in at J" in ssa
    assert "dominates its outgoing edge" in ssa
    typing = items["g_quick_band3_c15_static_dynamic_typing_medium_01"]["question_text"]
    assert "static mode" in typing and "dynamic mode" in typing
    assert "How many more output lines" in typing
