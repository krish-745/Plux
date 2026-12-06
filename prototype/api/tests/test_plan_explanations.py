"""Fix 18: plan changes say what changed in plain words: the goal by name, and after answers the topics that moved."""

from __future__ import annotations

from types import SimpleNamespace

from experiments.prototype_1_3.schemas import StudentProfile
from prototype.api import reasons
from prototype.api.engine import World


def test_answers_name_the_topics_that_moved_and_which_way():
    kt = {"stacks": {"prev_p": 0.40, "new_p": 0.62}, "queues": {"prev_p": 0.5, "new_p": 0.31},
          "heaps": {"prev_p": 0.5, "new_p": 0.505}}
    text = reasons.moved_sentence(kt, {"stacks": "Stacks", "queues": "Queues", "heaps": "Heaps"}.get)
    assert "went up for Stacks" in text and "went down for Queues" in text and "Heaps" not in text
    assert "No single answer" not in text
    assert reasons.moved_sentence({"heaps": {"prev_p": 0.5, "new_p": 0.5}}, str) is None
    assert reasons.moved_sentence(None, str) is None


def test_admin_goal_edit_names_both_goals():
    goals = {"GOAL_SDE": SimpleNamespace(name="Software engineer"), "GOAL_AI": SimpleNamespace(name="AI engineer")}
    w = World.__new__(World)
    w.buddy = SimpleNamespace(kg=SimpleNamespace(goals=goals))
    old = StudentProfile(student_id="S", programme="p", year=2, cgpa=7.4, goal_id="GOAL_SDE")
    new = old.model_copy(update={"goal_id": "GOAL_AI", "cgpa": 7.6})
    text = w._edit_reason(old, new, {"goal_id": "GOAL_AI", "cgpa": 7.6, "cgpa_known": True})
    assert "the goal from Software engineer to AI engineer" in text
    assert "the CGPA from 7.4 to 7.6" in text
    hours = w._edit_reason(old, old.model_copy(update={"weekly_hours_available": 2.0}), {"weekly_hours_available": 2.0})
    assert hours == "an admin changed weekly study time from 8 to 2 hours"
