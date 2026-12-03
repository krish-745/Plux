import json
from collections import Counter, defaultdict
from pathlib import Path

from bank.common import check_item, item_graph
from bank.families.quick_fd_c09.gen import FAMILY, SKILLS, _classify_claim, generate


def test_generation_coverage_shape_receipts_and_distinctness():
    items = generate(0)
    assert items == generate(seed=0)
    assert len(items) == 15
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for band, raw in (("medium", 8), ("hard", 12)):
        selected = [item for item in items if item["difficulty_raw"] == raw]
        if band == "medium":
            expected = dict.fromkeys(SKILLS, 3)
            assert len(selected) == 12
        else:
            expected = {"church_turing_thesis": 3}
            assert len(selected) == 3
        assert Counter(item["tests"][0]["skill"] for item in selected) == expected
    for item in items:
        assert not check_item(item)
        assert item_graph(item) == "cs"
        assert item["difficulty_raw"] == (8 if item["id"].split("_")[-2] == "medium" else 12)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"].strip() and item["hint"]["step"].strip()
        assert item["key_receipt"]["method"] != item["checked_by"]
        assert item["key_receipt"]["value"] == item["answer"]
        if item["format"] == "numeric":
            assert item["tolerance"] == 0
            assert int(item["answer"]) == item["answer_value"]
            assert "rounded" not in item["question_text"].lower()
        else:
            assert item["format"] == "mcq"
            assert item["key_receipt"]["value"] == item["answer"]
            assert len(item["options"]) == 4
            assert item["options"].count(item["options"]["ABCD".index(item["answer"])]) == 1


def test_thesis_mcq_planted_property_and_length_balance():
    items = [item for item in generate() if item["format"] == "mcq"]
    assert len(items) == 6
    positions = defaultdict(Counter)
    shortest = {"words": 0, "characters": 0}
    longest = {"words": 0, "characters": 0}
    for item in items:
        key = "ABCD".index(item["answer"])
        positions[len(item["options"])][key] += 1
        correct = item["options"][key]
        assert item["key_receipt"]["planted_property"] == "effective computability thesis"
        classifications = [_classify_claim(claim) for claim in item["options"]]
        assert classifications == [index == key for index in range(4)]
        assert correct not in item["question_text"]
        assert sum(reason == "" for reason in item["distractor_reasons"]) == 1
        for unit in ("words", "characters"):
            lengths = [len(option.split()) if unit == "words" else len(option) for option in item["options"]]
            chosen = lengths[key]
            shortest[unit] += chosen == min(lengths)
            longest[unit] += chosen == max(lengths)
    for counts in positions.values():
        distribution = [counts[index] for index in range(4)]
        assert max(distribution) - min(distribution) <= 1
    for unit in ("words", "characters"):
        assert shortest[unit] / len(items) <= 0.25, (unit, shortest[unit])
        assert longest[unit] / len(items) <= 0.25, (unit, longest[unit])


def test_stored_rows_equal_deterministic_generation():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    expected_bytes = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
        for item in sorted(items, key=lambda item: item["id"])
    ).encode("utf-8")
    stored_bytes = output.read_bytes()
    assert stored_bytes == expected_bytes
    assert stored_bytes == output.read_bytes()
    rows = [json.loads(line) for line in stored_bytes.decode("utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
