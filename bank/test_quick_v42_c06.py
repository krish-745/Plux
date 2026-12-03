import json
from pathlib import Path

import pytest

from bank.families.quick_v42_c06 import gen


@pytest.mark.parametrize("seed", [0, 19, 42])
def test_builder_keys_match_independent_checks(seed):
    import random
    for skill, builder in gen.BUILDERS.items():
        rng = random.Random(f"{seed}:{skill}")
        for level in range(3):
            _, _, result, checked, _, _, _, _ = builder(rng, level)
            assert result == checked


def test_output_shape_and_numeric_tolerances():
    items = gen.generate()
    assert len(items) == 12
    assert len({item["question_text"] for item in items}) == len(items)
    assert {item["tests"][0]["skill"] for item in items} == set(gen.BUILDERS)
    for item in items:
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        key = int(item["answer"])
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]


def test_output_matches_generated_items():
    path = Path(__file__).parent / "out" / "quick_v42_c06.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == gen.generate()
