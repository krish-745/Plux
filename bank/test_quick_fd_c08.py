import json
from collections import Counter
from pathlib import Path

from bank.common import check_item, item_graph
from bank.families.quick_fd_c08.gen import FAMILY, generate

EXPECTED = {
    "des_open_ended_questions": (3, 3),
    "des_the_mom_test": (3, 3),
    "des_testing_with_prototypes": (3, 3),
    "des_a_case_study_outcome": (3, 3),
    "des_moderated_vs_unmoderated": (3, 0),
}


def test_generated_rows_cover_assigned_design_leaf_bands_and_graph():
    items = generate(seed=0)
    counts = Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items)
    for skill, (medium, hard) in EXPECTED.items():
        assert counts[skill, 8] == medium
        assert counts[skill, 12] == hard
    assert len(items) == 27
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item_graph(item) == "design"
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 2)[0], "w": 1.0}]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["difficulty_raw"] == sum(item["difficulty_parts"].values())
        if item["difficulty_raw"] == 8:
            assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        else:
            assert item["difficulty_parts"] == {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}


def test_interview_mcqs_have_one_visible_property_and_balanced_keys():
    items = [item for item in generate(seed=0) if item["format"] == "mcq"]
    key_positions = Counter()
    for item in items:
        choices = item["options"]
        assert len(choices) == len(set(choices)) == 4
        key = "ABCD".index(item["answer"])
        key_positions[key] += 1
        skill = item["tests"][0]["skill"]
        if skill == "des_open_ended_questions":
            matches = [
                text.startswith(("What changed ", "How did you ", "Describe "))
                and not any(phrase in text.lower() for phrase in ("confusing about", "failed to find", "like more"))
                for text in choices
            ]
        else:
            matches = [
                any(p in text for p in ("Tell me about the last time", "Walk me through the last time"))
                and not any(w in text.lower() for w in ("frustrated", "hated", "wasted your time", "loved"))
                for text in choices
            ]
        assert sum(matches) == 1
        assert matches[key]
        assert item["key_receipt"]["value"] == item["answer"]
    assert max(key_positions.values()) - min(key_positions.values()) <= 1


def test_mcq_key_is_not_a_shortest_or_longest_choice():
    items = [item for item in generate(seed=0) if item["format"] == "mcq"]
    for measure in (lambda text: len(text.split()), len):
        shortest = longest = 0
        for item in items:
            lengths = [measure(option) for option in item["options"]]
            keyed = lengths["ABCD".index(item["answer"])]
            shortest += keyed == min(lengths)
            longest += keyed == max(lengths)
        assert shortest / len(items) <= 0.25
        assert longest / len(items) <= 0.25


def test_numeric_tolerance_exactness_and_stored_rows():
    items = generate(seed=0)
    again = generate(seed=0)
    assert items == again
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    expected_bytes = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in sorted(items, key=lambda item: item["id"])).encode("utf-8")
    assert output.read_bytes() == expected_bytes
    for item in items:
        if item["format"] != "numeric":
            continue
        if isinstance(item["answer_value"], int) or item["answer_value"].is_integer():
            assert item["tolerance"] == 0
            assert "rounded to" not in item["question_text"]
        else:
            assert "rounded to 1 decimal place" in item["question_text"]
            assert item["tolerance"] == 0.05
        value = float(item["answer"])
        assert abs(value - item["answer_value"]) < 1e-9
