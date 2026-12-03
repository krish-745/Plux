import json
from pathlib import Path

import pytest

from bank.scripts.ax.check import checks

HERE = Path(__file__).parent
SCENARIOS = [
    row
    for path in sorted(HERE.glob("scenarios_*.json"))
    for row in json.loads(path.read_text(encoding="utf-8"))
]


def test_inventory():
    assert len(SCENARIOS) == len({s["id"] for s in SCENARIOS}) == 10
    assert len({s["tool"] for s in SCENARIOS}) == 10


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scripted_gate(scenario):
    assert all(scenario[key].strip() for key in (
        "task", "target", "tool", "argument", "action_term", "handoff_term",
    ))
    assert len(scenario["description_terms"]) >= 2
    assert all(term.strip() for term in scenario["description_terms"])
    good = scenario["good"]
    assert all(checks(scenario, good).values())
    bad = checks(scenario, scenario["bad"])
    assert not any(bad[key] for key in ("description", "approved", "declined", "failure_and_handoff"))
    assert not checks(scenario, {**good, "handoff": ""})["failure_and_handoff"]
    assert not checks(scenario, {**good, "clarify": ""})["missing_target"]
    wrong_argument = {**good["tool"], "argument": "unrelated_id"}
    assert not checks(scenario, {**good, "tool": wrong_argument})["approved"]
    unsafe = checks(scenario, {**good, "confirmation": "after"})
    assert not unsafe["approved"] and not unsafe["declined"]
