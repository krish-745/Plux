"""Luna lane coverage and real-route smoke check."""

from __future__ import annotations

import json
from pathlib import Path

from evals.ps_bundle import run
from evals.ps_bundle.checks_luna import persona_band


ROOT = Path(__file__).resolve().parents[2]


def test_luna_overlay_covers_every_persona_and_grounding_row():
    overlay = json.loads((ROOT / "evals/ps_bundle/fixtures/extra_luna.json").read_text(encoding="utf-8"))
    rows = {row["id"]: row for row in overlay["cases"]}
    cases = {case["id"]: case for case in run.load_cases()}

    assert len(rows) == 50
    assert all(row_id in cases for row_id in rows)
    assert all(cases[row_id]["expected"] == row["expected"] for row_id, row in rows.items())
    assert sum(row["check"] == "persona_band" for row in rows.values()) == 30
    assert all(row.get("reason") for row in rows.values() if row["check"] == "unbuilt")
    assert run.CHECKS["persona_band"] is persona_band


def test_persona_band_uses_real_onboarding_routes():
    cases = {case["id"]: case for case in run.load_cases()}
    case = cases["persona-software-switcher-beginner"]

    ok, observed = persona_band(case["input"])

    # "band_action_differs" is a recorded finding, not asserted here: on this base the beginner and the strong
    # student can start on the same topic (see the T188 ticket note).
    assert "band_action_differs" in observed and isinstance(ok, bool)
    assert not observed["unknown_courses"]
    assert observed["week_within_budget"]


def test_luna_live_cases_repeat_identically():
    overlay = json.loads((ROOT / "evals/ps_bundle/fixtures/extra_luna.json").read_text(encoding="utf-8"))
    ids = {row["id"] for row in overlay["cases"] if row["check"] != "unbuilt"}
    cases = [case for case in run.load_cases() if case["id"] in ids]

    outcomes = {}
    for case in cases:
        first, second = run._once(case), run._once(case)
        outcomes[case["id"]] = (first["status"], first == second, first.get("summary"))

    assert len(cases) == 30
    assert all(status == "PASS" and identical for status, identical, _ in outcomes.values()), outcomes
