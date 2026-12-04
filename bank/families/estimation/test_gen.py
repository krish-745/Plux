import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.estimation.gen import generate, rounded


def test_estimates():
    data = json.loads(Path(__file__).with_name("figures.json").read_text(encoding="utf-8"))
    items = generate(0)
    assert len(items) == 40
    assert items == generate(0)
    assert not check_spread(items)
    counts = Counter(r["code"] for item in items for r in item["figures_used"])
    assert len(counts) >= 8 and max(counts.values()) <= 8
    assert {i["format"] for i in items} == {"mcq", "numeric"}
    keys = Counter(i["answer"] for i in items if i["format"] == "mcq")
    assert all(.15 <= keys[key] / sum(keys.values()) <= .35 for key in "ABCD")
    assert sum(i["format"] == "mcq" and i["difficulty_raw"] >= 12 for i in items) >= 2
    for item in items:
        assert not check_item(item)
        first, second = item["figures_used"]
        assert first in data["figures"] and second in data["figures"]
        assert first["year"] == second["year"]
        assert item["source"] == first
        a, b = float(first["value"]), float(second["value"])
        kind, scale = item["calculation"]["kind"], item["calculation"]["scale"]
        expected = (a*b/(1000*scale), a*b/scale, scale*a/b,
                    scale*a/(100-b), a*b/(100*scale))[kind]
        answer = item["options"]["ABCD".index(item["answer"])] if item["format"] == "mcq" else item["answer"]
        precision = .05 if item["format"] == "mcq" else .005
        assert abs(float(Fraction(answer.replace(",", "")))-expected) <= precision * abs(expected)
        if item["format"] == "numeric":
            assert item["log_tolerance"] == 0.3
            assert "/" not in answer and "e" not in answer.lower()
        else:
            assert len(set(item["options"])) == 4


def test_display_rounding():
    assert rounded(Fraction("8.8"), 3) == "8.80"
    assert rounded(Fraction(2051), 3) == "2050"
    assert rounded(Fraction(2012), 2, grouping=True) == "2,000"
    assert rounded(Fraction("0.001234"), 2) == "0.0012"


def test_difficulty_distribution():
    items = generate(0)
    counts = Counter(item["difficulty_raw"] for item in items)
    assert max(counts.values()) <= .4 * len(items)
    assert all(len(set(counts) & set(range(lo, hi + 1))) >= 3 for lo, hi in ((4, 7), (8, 11), (12, 16)))


def test_written_bytes():
    expected = (Path(__file__).parents[2] / "out" / "estimation.jsonl").read_bytes()
    for _ in range(2):
        actual = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(generate(0), key=lambda x: x["id"]))
        assert actual.encode("utf-8") == expected
