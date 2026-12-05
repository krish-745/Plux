"""The default app seed includes cohort150 and keeps goal-map gaps explicit."""

from __future__ import annotations

import pytest


@pytest.fixture
def unfiltered_world(client, monkeypatch):
    from prototype.api import engine

    filtered = engine.world()
    try:
        with monkeypatch.context() as scope:
            scope.setenv("P1_STUDENTS", "")
            scope.setattr(engine, "_world", None)
            try:
                yield engine.world()
            finally:
                if engine._world is not None:
                    engine._world._stack.close()
                    engine._world.store.db.close()
    finally:
        filtered.reset()


def test_fresh_world_seeds_all_visible_profiles_and_notes_unmapped_goals(unfiltered_world, client):
    world = unfiltered_world
    assert len(world.seed_ids) == 169
    assert {"S026", "S028", "N01", "C001", "N04", "T01", "C145", "E001"} <= set(world.seed_ids)
    print(f"Extra profiles with unmapped courses or no plan: {world.extra_unplanned}")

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
        response = client.get(f"/api/students/{sid}/today")
        assert response.status_code == 200 and "restart" in response.json()

    from prototype.api import goal_graphs
    from prototype.api.engine2.levels_router import lab_levels

    assert goal_graphs.plan_scope(world.kg, "")["id"] == ""
    assert lab_levels("C026")["goal"] is None

    from prototype.api.views import today

    after_horizon = today(world, "C028")
    assert after_horizon["error"] == "blocked"
    assert after_horizon["detail"]["blocked_by"] == "PLANNING_HORIZON"
    assert client.get("/api/students/C028/today").json() == after_horizon
    after_horizon_ready = ready_next(world, "C028")
    assert after_horizon_ready["goal"] is None
    assert after_horizon_ready["topics"] == []
