from fractions import Fraction
from collections import Counter
from pathlib import Path
import json

from bank.common import check_item, check_spread
from bank.families.mental_maths.gen import cases, generate


def test_items():
    items = generate(0)
    assert items == generate(0)
    assert not check_spread(items)
    assert len({x["question_text"] for x in items}) == len(items)
    for item, (_, _, expression, expected) in zip(items, cases(0)):
        assert not check_item(item)
        expression = expression.replace(" of ", " * ")
        if "%" in expression:
            percent, rest = expression.split("% * ")
            independent = Fraction(int(percent), 100) * eval(rest, {"__builtins__": {}})
        else:
            # Decimal division is independently evaluated as floating point.
            independent = eval(expression, {"__builtins__": {}})
        value = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
        assert abs(float(Fraction(value)) - independent) < 1e-9
        assert Fraction(value) == expected
        if item["format"] == "mcq":
            assert all("/" not in option for option in item["options"])
            if Fraction(value) > 0:
                assert all(Fraction(option) >= 0 for option in item["options"])
            if "." not in expression and "%" not in expression:
                assert not any("decimal point" in reason for reason in item["distractor_reasons"])
                assert all(Fraction(option) not in (expected * 10, expected / 10)
                           for option in item["options"] if Fraction(option) != expected)
        else:
            assert "/" not in item["answer"]


def test_written_bytes_and_key_distribution():
    items = generate(0)
    counts = Counter(x["answer"] for x in items if x["format"] == "mcq")
    assert all(.15 <= counts[k] / sum(counts.values()) <= .35 for k in "ABCD")
    expected = (Path(__file__).parents[2] / "out" / "mental_maths.jsonl").read_bytes()
    assert encoded(items) == expected
    assert encoded(generate(0)) == expected


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(item["difficulty_raw"] for item in items)
    assert max(counts.values()) <= .4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))


def encoded(items):
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
