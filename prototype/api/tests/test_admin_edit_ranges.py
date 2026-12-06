"""Fix 15: the admin profile edit refuses what the student route would never allow."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from experiments.prototype_1_3.schemas import StudentProfile
from prototype.api import admin_edit


@pytest.fixture
def w():
    p = StudentProfile(student_id="N01", programme="p", year=2, cgpa=7.4, goal_id="GOAL_SDE", current_semester=3)
    return SimpleNamespace(profile=lambda sid: p, buddy=SimpleNamespace(kg=SimpleNamespace(goals={"GOAL_SDE": 1}, micro=set())))


@pytest.mark.parametrize("changes,fragment", [
    ({"weekly_hours_available": 0.05}, "between 1 and 40"),
    ({"weekly_hours_available": 41}, "between 1 and 40"),
    ({"current_semester": 8}, "one semester at a time"),
    ({"cgpa": 11}, "CGPA must be between 0 and 10"),
    ({"preferred_modalities": ["podcast"]}, "Learning preference"),
])
def test_out_of_range_edits_are_refused(w, changes, fragment):
    assert fragment in (admin_edit._profile_problem(w, "N01", changes) or "")


@pytest.mark.parametrize("changes", [{"weekly_hours_available": 1}, {"weekly_hours_available": 40},
                                     {"current_semester": 4}, {"current_semester": 2}, {"cgpa": 7.6}])
def test_in_range_edits_pass(w, changes):
    assert admin_edit._profile_problem(w, "N01", changes) is None
