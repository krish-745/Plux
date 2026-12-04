import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_t192_c01.gen import FAMILY, generate


def test_each_thin_leaf_has_three_unique_exact_items_with_independent_keys():
    items = generate()
    expected = {
        "lifecycle_discovery", "x_agents_mcp", "x_behavioural_collaboration",
        "x_handling_ambiguity", "x_leadership_principles", "x_machine_coding",
        "x_owasp_top_10", "x_past_ml_projects",
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(expected, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert int(item["answer"]) == float(item["answer_value"])
        assert item["hint"].keys() == {"nudge", "step"}


def test_one_unit_offsets_are_rejected_and_output_matches_generator():
    items = generate()
    output = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])

    for item in items:
        key = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - key) <= tolerance
        assert accepts(key)
        assert not accepts(key - 1)
        assert not accepts(key + 1)

