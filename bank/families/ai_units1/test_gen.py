import json
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.ai_units1 import gen


def test_shape_spread_and_determinism():
    items = gen.generate(0)
    assert items == gen.generate(0) and len(items) == 66
    assert not check_spread(items) and all(not check_item(i) for i in items)
    assert {i["tests"][0]["skill"] for i in items} == set(gen.SKILLS)


def test_two_methods_agree_on_multiple_seeds():
    for seed in range(5):
        assert len(gen.build(seed)) == 66


def test_written_bytes_are_the_bank():
    p = Path(__file__).parents[2] / "out" / "ai_units1.jsonl"
    assert [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] == gen.generate(0)
