import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from bank.scripts.founder_cases.check import matches_decision

HERE = Path(__file__).parent
CASES = [
    row
    for path in sorted(HERE.glob("cases_*.json"))
    for row in json.loads(path.read_text(encoding="utf-8"))
]


def test_inventory():
    assert len(CASES) == len({case["id"] for case in CASES}) == 20
    assert len({case["title"] for case in CASES}) == 20


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case_schema_and_decision(case):
    base_fields = {"id", "title", "situation", "question", "options", "expert", "outcome"}
    metadata_fields = {"skill_ids", "skill_unmapped_reason"}
    assert base_fields <= set(case) <= base_fields | metadata_fields
    assert bool(case.get("skill_ids")) != bool(case.get("skill_unmapped_reason"))
    for field in ("id", "title", "situation", "question", "outcome"):
        assert isinstance(case[field], str) and case[field].strip()
    assert len(case["situation"].split()) <= 180
    options = case["options"]
    assert isinstance(options, dict) and len(options) >= 3
    assert all(k.strip() and isinstance(v, str) and v.strip() for k, v in options.items())
    expert = case["expert"]
    assert set(expert) == {"decision", "reasons"}
    assert expert["decision"] in options
    assert isinstance(expert["reasons"], list) and len(expert["reasons"]) >= 2
    assert all(isinstance(r, str) and r.strip() for r in expert["reasons"])
    assert len(set(expert["reasons"])) == len(expert["reasons"])
    for option in options:
        assert matches_decision(case, option) == (option == expert["decision"])
    assert not matches_decision(case, None)


@pytest.mark.parametrize("unit", ["characters", "words"])
def test_expert_option_length(unit):
    longest = shortest = 0
    for case in CASES:
        lengths = {}
        for key, text in case["options"].items():
            words = text.split()
            lengths[key] = len(words) if unit == "words" else len(" ".join(words))
        expert_length = lengths[case["expert"]["decision"]]
        # A tie still makes the expert option eligible for the shortcut.
        longest += expert_length == max(lengths.values())
        shortest += expert_length == min(lengths.values())
    assert longest / len(CASES) <= 0.25, (unit, longest)
    assert shortest / len(CASES) <= 0.25, (unit, shortest)


def test_expert_option_position():
    positions = defaultdict(Counter)
    for case in CASES:
        keys = list(case["options"])
        positions[len(keys)][keys.index(case["expert"]["decision"])] += 1
    for size, counts in positions.items():
        distribution = [counts[slot] for slot in range(size)]
        assert max(distribution) - min(distribution) <= 1, (size, distribution)
