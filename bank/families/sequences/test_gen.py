from bank.common import check_item, check_spread
from bank.families.sequences.gen import generate, predictions
from collections import Counter
from pathlib import Path
import json


def test_sequences():
    items = generate(0)
    assert items == generate(0)
    assert len(items) == 60
    assert not check_spread(items)
    for item in items:
        assert not check_item(item)
        shown = [int(x) for x in item["question_text"].split(": ")[1].split(", ")[:-1]]
        value = int(item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"])
        if item["format"] == "mcq":
            assert all(int(option) not in shown for option in item["options"])
        assert set(predictions(shown).values()) == {value}
        question = item["question_text"]
        if "arithmetic sequence" in question and "interleaved" not in question:
            independent = 2 * shown[-1] - shown[-2]
        elif "geometric" in question:
            independent = shown[-1] * shown[-1] // shown[-2]
        elif "second differences" in question:
            independent = 3 * shown[-1] - 3 * shown[-2] + shown[-3]
        elif "alternating sign" in question:
            independent = -shown[-2] - 2 * shown[-1]
        elif "interleaved" in question:
            independent = 2 * shown[-2] - shown[-4]
        else:
            independent = shown[-1] + shown[-2]
        assert independent == value


def test_written_bytes_and_key_distribution():
    items = generate(0)
    counts = Counter(x["answer"] for x in items if x["format"] == "mcq")
    assert all(.15 <= counts[k] / sum(counts.values()) <= .35 for k in "ABCD")
    expected = (Path(__file__).parents[2] / "out" / "sequences.jsonl").read_bytes()
    assert encoded(items) == expected
    assert encoded(generate(0)) == expected


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(item["difficulty_raw"] for item in items)
    assert max(counts.values()) <= .4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))


def encoded(items):
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
