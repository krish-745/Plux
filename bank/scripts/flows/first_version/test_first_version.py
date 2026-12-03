import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from harness import CHECKS, FUNNEL, VALIDATOR, run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


BRIEFS = {brief["id"]: brief for brief in load(HERE.parent / "first_version_briefs.json")}
FAULTS = {
    "missing_error": {"invalid_feedback"},
    "duplicate_done": {"success_once", "funnel_order"},
    "cta_below_fold": {"first_viewport"},
    "missing_required_field": {"brief_fields", "invalid_feedback"},
}


def build(brief_id, name="reference"):
    return load(HERE / "fixtures" / brief_id / f"{name}.json")


@pytest.mark.parametrize("brief_id", BRIEFS)
def test_reference_passes(brief_id, monkeypatch):
    def no_network(*args, **kwargs):
        pytest.fail("The fake visitor attempted to open a socket")

    monkeypatch.setattr("socket.socket", no_network)
    result = run(build(brief_id), BRIEFS[brief_id])
    assert result["passed"]
    assert result["score"] == 100
    assert tuple(result["steps"]) == CHECKS
    assert all(step["passed"] and step["reason"] for step in result["steps"].values())
    assert tuple(result["events"]) == FUNNEL


@pytest.mark.parametrize("brief_id", BRIEFS)
@pytest.mark.parametrize("fault", FAULTS)
def test_planted_faults(brief_id, fault):
    reference = build(brief_id)
    broken = build(brief_id, fault)
    if fault == "cta_below_fold":
        assert sorted(reference["blocks"], key=lambda block: block["kind"]) == sorted(
            broken["blocks"], key=lambda block: block["kind"]
        )
    else:
        assert sum(a != b for a, b in zip(reference["blocks"], broken["blocks"], strict=True)) == 1
    result = run(broken, BRIEFS[brief_id])
    assert not result["passed"]
    assert {check for check, step in result["steps"].items() if not step["passed"]} == FAULTS[fault]
    assert all(step["reason"] for step in result["steps"].values())


@pytest.mark.parametrize("spec", [{}, {"version": 1, "blocks": []}, None, {"version": 1, "blocks": [42]}])
def test_blank_or_malformed_build_scores_zero(spec):
    result = run(spec, BRIEFS["term_break_rides"])
    assert not result["passed"]
    assert result["score"] == 0
    assert tuple(result["steps"]) == CHECKS
    assert all(not step["passed"] and step["reason"] for step in result["steps"].values())


def test_event_order_is_checked_independently_of_success_count():
    spec = build("term_break_rides")
    spec["blocks"][0]["events"], spec["blocks"][2]["events"] = (
        spec["blocks"][2]["events"], spec["blocks"][0]["events"],
    )
    result = run(spec, BRIEFS["term_break_rides"])
    assert result["steps"]["success_once"]["passed"]
    assert not result["steps"]["funnel_order"]["passed"]


def test_confirmation_checks_the_briefs_outcome():
    spec = build("term_break_rides")
    spec["blocks"][4]["text"] = "Sorry, no match found."
    result = run(spec, BRIEFS["term_break_rides"])
    assert not result["steps"]["valid_confirmation"]["passed"]


def test_schema():
    Draft202012Validator.check_schema(VALIDATOR.schema)


def test_brief_metadata():
    raw = load(HERE.parent / "first_version_briefs.json")
    assert len(raw) == len(BRIEFS) >= 4
    assert [brief["id"] for brief in raw if brief["default"]] == ["term_break_rides"]
    founder_ids = {skill["id"] for skill in load(ROOT / "seed_data/kg/founder/kg_skills.json")}
    assert any(goal["id"] == "goal_founder" for goal in load(ROOT / "kg/founder/goals.json"))
    for brief in raw:
        skills = brief["skill_ids"]
        assert set(skills) == {
            "fnd_a_first_version_onboarding",
            "fnd_mvp_types_landing_page_concierge_wizard_of_oz",
            "fnd_scoping_an_mvp",
            "fnd_shipping_fast",
        } <= founder_ids
        assert len(skills) == len(set(skills))
        assert brief["goal_ids"] == ["goal_founder"]
        assert brief["card_id"] == "first_version"
