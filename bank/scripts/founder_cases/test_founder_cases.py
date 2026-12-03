import json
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
    assert set(case) == {"id", "title", "situation", "question", "options", "expert", "outcome"}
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
