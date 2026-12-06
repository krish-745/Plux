"""Fix 14: a catalogue change never leaves students on their old plan silently."""

from __future__ import annotations

from prototype.api import course_changes


def test_replan_summary_names_every_student_left_on_the_old_plan():
    out = course_changes.replan_summary({
        "S1": {"status": "replanned", "version": 3}, "S2": {"status": "unchanged", "version": 2},
        "S3": {"status": "failed", "version": None, "error": "RulesInfeasible: ['OFFERED_CSX19']"},
        "S4": {"status": "invalid", "version": 5, "error": "plan_invalid"}, "S5": {"status": "no_plan", "version": None}})
    assert out["counts"] == {"replanned": 1, "unchanged": 1, "failed": 1, "invalid": 1, "no_plan": 1}
    assert [f["student"] for f in out["failed"]] == ["S3", "S4"]
    assert "2 student plans could not be rebuilt" in out["message"] and "OFFERED_CSX19" in out["message"]
    assert course_changes.replan_summary({"S1": {"status": "replanned"}})["message"] is None

