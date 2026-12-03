"""The default app seed includes cohort150 and keeps goal-map gaps explicit."""

from __future__ import annotations

import pytest


@pytest.fixture
def no_student_filter(monkeypatch):
    monkeypatch.setenv("P1_STUDENTS", "")


@pytest.fixture
def unfiltered_client(no_student_filter, client):
    return client


def test_fresh_world_seeds_all_visible_profiles_and_notes_unmapped_goals(unfiltered_client):
    from prototype.api import engine

    world = engine._world
    assert world is not None
    assert len(world.seed_ids) == 132
    assert {"S026", "S028", "N01", "C001", "N04", "T01"} <= set(world.seed_ids)

    for sid in ("C026", "N06", "C039"):
        plan = world.latest(sid)[1]
        assert plan["notes"][0]["type"] == "no_goal"
        assert plan["goal_id"] == ""

    for sid, raw_goal in {
        "S1025": "data_analytics",
        "C037": "robotics_hardware",
        "C038": "medical_pg",
    }.items():
        plan = world.latest(sid)[1]
        note = plan["notes"][0]
        assert plan["goal_id"] == ""
        assert note["type"] == "not_published"
        assert note["rule"] == "goal_planning_map"
        assert raw_goal in note["rule_text"]

    from prototype.api.strength import ready_next

    for sid in ("C026", "N06"):
        ready = ready_next(world, sid, limit=1000)
        assert ready["goal"] is None
        assert ready["topics"]

    from prototype.api import goal_graphs
    from prototype.api.engine2.levels_router import student_levels

    assert goal_graphs.plan_scope(world.kg, "")["id"] == ""
    assert student_levels("C026")["goal"] is None

    from prototype.api.views import today

    after_horizon = today(world, "C028")
    assert after_horizon["error"] == "blocked"
    assert after_horizon["detail"]["blocked_by"] == "PLANNING_HORIZON"
    after_horizon_ready = ready_next(world, "C028")
    assert after_horizon_ready["goal"] is None
    assert after_horizon_ready["topics"] == []
