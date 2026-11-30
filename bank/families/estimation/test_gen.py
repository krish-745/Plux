import json
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.estimation.gen import generate
import json


def test_estimates():
    figures = json.loads(Path(__file__).with_name("figures.json").read_text(encoding="utf-8"))
    items = generate(0)
    assert len(items) == len(figures) == 40
    assert items == generate(0)
    assert not check_spread(items)
    for item in items:
        assert not check_item(item)
        assert item["source"] in figures
        assert int(item["answer"]) == item["source"]["value"]
        assert item["log_tolerance"] == 0.3


def test_written_bytes():
    expected = (Path(__file__).parents[2] / "out" / "estimation.jsonl").read_bytes()
    assert encoded(generate(0)) == expected
    assert encoded(generate(0)) == expected


def encoded(items):
    return "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in sorted(items, key=lambda x: x["id"])).encode("utf-8")
