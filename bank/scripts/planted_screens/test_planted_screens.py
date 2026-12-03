import json
from pathlib import Path

import pytest

from bank.scripts.planted_screens.check import (
    accepts_fix, contrast, issue_list, planted_design, score_critique, solve,
)

HERE = Path(__file__).parent
SCREENS = [
    row
    for path in sorted(HERE.glob("screens_*.json"))
    for row in json.loads(path.read_text(encoding="utf-8"))
]


def test_inventory():
    assert len(SCREENS) == len({s["id"] for s in SCREENS}) == 30
    assert len({s["title"] for s in SCREENS}) == 30
    assert set.union(*(issue_list(s) for s in SCREENS)) == {
        "contrast", "target", "grid", "error_state", "primary_action", "system_status", "user_control",
    }


@pytest.mark.parametrize("screen", SCREENS, ids=[s["id"] for s in SCREENS])
def test_reference_gate(screen):
    assert screen["title"].strip() and screen["brief"].strip()
    assert screen["expected_action"].strip()
    assert set(screen["reference"]) == {
        "text_color", "surface_color", "target_size", "column_starts", "error_message",
        "primary_labels", "status_message", "back_label",
    }
    assert set(screen["planting"]) <= screen["reference"].keys()
    for design in (screen["reference"], planted_design(screen)):
        assert len(design["target_size"]) == 2 and all(
            type(n) is int and n > 0 for n in design["target_size"]
        )
        assert len(design["column_starts"]) >= 2 and all(
            type(x) is int and x >= 0 for x in design["column_starts"]
        )
    expected = issue_list(screen)
    assert 3 <= len(expected) <= 6
    assert solve(screen) == expected
    assert score_critique(screen, solve(screen)) == {"recall": 1.0, "precision": 1.0}
    assert score_critique(screen, []) == {"recall": 0.0, "precision": 0.0}
    assert score_critique(screen, expected | {"fabricated"})["precision"] < 1.0
    fixed = screen["reference"]
    assert accepts_fix(screen, fixed)
    assert not accepts_fix(screen, planted_design(screen))
    regressions = {
        "contrast": {"text_color": fixed["surface_color"]},
        "target": {"target_size": [23, 24]},
        "grid": {"column_starts": [0, 30]},
        "error_state": {"error_message": ""},
        "primary_action": {"primary_labels": ["OK", "Continue"]},
        "system_status": {"status_message": ""},
        "user_control": {"back_label": ""},
    }
    for rule in regressions.keys() - expected:
        assert not accepts_fix(screen, {**fixed, **regressions[rule]})
    assert not accepts_fix(screen, {**fixed, "target_size": [24]})
    assert not accepts_fix(screen, {**fixed, "column_starts": []})


def test_contrast_formula():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#777777", "#ffffff") < 4.5
    assert contrast("#767676", "#ffffff") >= 4.5
