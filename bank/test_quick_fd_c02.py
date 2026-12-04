import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item, item_graph
from bank.families.quick_fd_c02.gen import FAMILY, generate


SKILLS = {
    "fnd_doing_things_that_don_t_scale",
    "fnd_mvp_types_landing_page_concierge_wizard_of_oz",
    "fnd_pain_vs_nice_to_have",
    "fnd_problem_solution_fit",
    "fnd_scoping_an_mvp",
}


def test_three_distinct_items_cover_each_requested_skill_and_band():
    items = generate(seed=0)
    counts = Counter((item["tests"][0]["skill"], band(item["difficulty_raw"])) for item in items)
    expected = {
        ("fnd_doing_things_that_don_t_scale", "medium"): 3,
        **{(skill, level): 3 for skill in SKILLS - {"fnd_doing_things_that_don_t_scale"}
           for level in ("medium", "hard")},
    }
    assert counts == expected
    assert len(items) == 27
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)


def test_graph_shape_hints_difficulty_and_independent_receipts():
    for item in generate(seed=0):
        assert not check_item(item)
        assert item_graph(item) == "founder"
        assert item["format"] == "numeric"
        assert item["difficulty_parts"] == (
            {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
            if item["difficulty_raw"] == 8 else
            {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        )
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"] == f"independent: {item['checked_by']}"
        assert item["tolerance"] == 0
        if item["tolerance"]:
            assert "nearest whole point" in item["question_text"].lower()
            key = float(item["answer"])
            assert abs((key + item["tolerance"]) - key) <= item["tolerance"]
            assert abs((key + item["tolerance"] + 0.01) - key) > item["tolerance"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"].strip() and item["hint"]["step"].strip()
        assert len(item["tests"]) == 1
        assert item["tests"][0]["skill"] in SKILLS
        assert item["tests"][0]["w"] == 1.0


def test_deterministic_generation_matches_stored_jsonl():
    first = generate(seed=0)
    second = generate(seed=0)
    assert first == second
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    raw = output.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    expected = sorted(first, key=lambda row: row["id"])
    assert rows == expected
    assert raw == "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in expected).encode()


def test_exact_keys_and_two_hand_checks():
    answers = {row["id"]: row["answer"] for row in generate(seed=0)}
    assert answers["g_quick_fd_c02_fnd_doing_things_that_don_t_scale_8_01"] == "10"
    assert answers["g_quick_fd_c02_fnd_mvp_types_landing_page_concierge_wizard_of_oz_12_04"] == "16"
    assert answers["g_quick_fd_c02_fnd_scoping_an_mvp_12_06"] == "24"
