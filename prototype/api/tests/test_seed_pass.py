"""Fix 10: a seed student, who never onboarded, gets a pass front from the profile, in onboarding's shape."""

from __future__ import annotations

from types import SimpleNamespace

from experiments.prototype_1_3.schemas import StudentProfile
from prototype.api import onboarding_v4


def test_seed_pass_has_onboardings_shape_and_no_grades(monkeypatch):
    monkeypatch.setattr(onboarding_v4, "goal_name", lambda g: {"GOAL_QUANT": "Quantitative trading and research"}[g])
    p = StudentProfile(student_id="C011", programme="BS Economics", year=3, cgpa=7.93, goal_id="GOAL_QUANT",
                       current_semester=6, weekly_hours_available=12, preferred_modalities=["practice"])
    out = onboarding_v4.pass_from_profile(SimpleNamespace(profile=lambda sid: p), "C011")
    assert set(out) == {"intro", "tags", "teach"} and out["teach"] is None
    assert out["intro"] == "Third-year BS Economics student, heading for quantitative trading and research."
    assert out["tags"] == ["learns by doing", "all in"]
    assert "7.9" not in str(out)
