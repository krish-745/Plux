import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.estimation.gen import generate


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
        assert abs(float(Fraction(answer))-expected) < 1e-7 * max(1, abs(expected))
        if item["format"] == "numeric":
            assert item["log_tolerance"] == 0.3


def test_written_bytes():
    expected = (Path(__file__).parents[2] / "out" / "estimation.jsonl").read_bytes()
    for _ in range(2):
        actual = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(generate(0), key=lambda x: x["id"]))
        assert actual.encode("utf-8") == expected
