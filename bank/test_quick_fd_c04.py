import json
from collections import Counter, defaultdict
from pathlib import Path

from bank.common import check_item, graph_of, item_graph
from bank.families.quick_fd_c04.gen import FAMILY, generate

EXPECTED = {
    "fnd_recruiting_interviewees",
    "fnd_shipping_fast",
    "fnd_clickable_mockups_figma",
    "fnd_paper_prototypes",
}


def test_three_distinct_items_cover_each_founder_leaf_at_both_bands():
    items = generate(seed=0)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 6)
    assert Counter((item["tests"][0]["skill"], item["difficulty_raw"]) for item in items) == {
        (skill, raw): 3 for skill in EXPECTED for raw in (8, 12)
    }
    for item in items:
        assert not check_item(item)
        skill = item["tests"][0]["skill"]
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert item_graph(item) == "founder"
        assert graph_of(FAMILY) == "cs"  # quick_fd routing is selected from the tested leaf
        assert item["format"] == "numeric"
        assert item["difficulty_parts"] == (
            {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
            if item["difficulty_raw"] == 8
            else {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}
        )
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert item["tolerance"] == 0
        assert set(item["hint"]) == {"nudge", "step"}
        assert len(item["solution"].split()) >= 10


def test_seeded_generation_and_stored_jsonl_are_byte_deterministic():
    items = generate(seed=0)
    assert items == generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    expected = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
        for item in sorted(items, key=lambda row: row["id"])
    ).encode("utf-8")
    assert output.read_bytes() == expected


def test_numeric_keys_and_exact_tolerance():
    for item in generate(seed=0):
        answer = int(item["answer"])
        assert str(answer) == item["answer"]
        assert item["tolerance"] == 0
        assert abs(answer - float(item["answer_value"])) < 1e-12
        assert abs(answer - answer) <= item["tolerance"]
        assert not abs((answer - 1) - answer) <= item["tolerance"]
        assert not abs((answer + 1) - answer) <= item["tolerance"]


def test_mcq_key_balance_rules_if_any_multiple_choice_items_are_added():
    mcqs = [item for item in generate(seed=0) if item["format"] == "mcq"]
    if not mcqs:
        return
    positions = defaultdict(Counter)
    for item in mcqs:
        options = item["options"]
        key = "ABCD".index(item["answer"])
        positions[len(options)][key] += 1
        lengths = {
            index: (len(" ".join(option.split())), len(option.split()))
            for index, option in enumerate(options)
        }
        for unit in (0, 1):
            values = [length[unit] for length in lengths.values()]
            shortest = values[key] == min(values)
            longest = values[key] == max(values)
            if unit == 0:
                item.setdefault("_key_chars", []).append((shortest, longest))
            else:
                item.setdefault("_key_words", []).append((shortest, longest))
    for size, counts in positions.items():
        distribution = [counts[position] for position in range(size)]
        assert max(distribution) - min(distribution) <= 1
    for field in ("_key_chars", "_key_words"):
        keyed_shortest = sum(shortest for item in mcqs for shortest, _ in item[field])
        keyed_longest = sum(longest for item in mcqs for _, longest in item[field])
        total = len(mcqs)
        assert keyed_shortest / total <= 0.25
        assert keyed_longest / total <= 0.25
