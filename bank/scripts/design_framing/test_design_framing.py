"""Check the framing key, score boundaries and option placement."""

from collections import Counter
import json
from pathlib import Path

import pytest

from bank.scripts.design_framing.check import grade, reference

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_reference_and_blank(case):
    answers = reference(case)
    assert len(answers) == 3
    assert grade(case, answers) == 1
    assert grade(case, {}) == grade(case, None) == grade(case, "") == 0
    for item in case["items"]:
        assert len(set(item["options"])) == 4
        assert item["reason"]
        wrong = (item["key"] + 1) % 4
        assert grade(case, {**answers, item["task"]: wrong}) == pytest.approx(2 / 3)


def test_key_position_balance():
    for task in ("problem", "assumption", "hmw"):
        keys = Counter(item["key"] for case in CASES for item in case["items"] if item["task"] == task)
        assert keys == Counter({position: 1 for position in range(4)})
