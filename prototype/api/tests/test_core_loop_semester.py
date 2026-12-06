"""Step 8: the semester plan comes from the core loop's degree rules; P1_SEMESTER_PLANNER=p1_3 gives the old one."""

from experiments.core_loop_final.degree_rules.verify import verify_plan
from experiments.prototype_1_3 import macro


def _world(client):
    from prototype.api import engine

    client.post("/api/admin/reset")
    return engine.world()


def _first_with_plan(w):
    for sid in w.seed_ids:
        plan = w.store.latest_plan(sid)
        if plan and any(plan[1]["semesters"].values()):
            return sid, plan[1]
    raise AssertionError("no seeded student has a semester plan")


def test_default_semester_plan_comes_from_the_core_loop(client, monkeypatch):
    monkeypatch.delenv("P1_SEMESTER_PLANNER", raising=False)
    w = _world(client)
    assert macro.SEMESTER_SOLVER is not None
    sid, plan = _first_with_plan(w)
    assert plan["semester_planner"] == "core_loop"
    assert w.buddy._macro(sid).planner == "core_loop"


def test_the_flag_gives_the_old_planner(client, monkeypatch):
    w = _world(client)
    sid, _ = _first_with_plan(w)
    monkeypatch.setenv("P1_SEMESTER_PLANNER", "p1_3")
    assert w.buddy._macro(sid).planner == "p1_3"


def test_a_failing_core_loop_planner_falls_back_to_the_old_one(client, monkeypatch, caplog):
    w = _world(client)
    sid, _ = _first_with_plan(w)
    monkeypatch.delenv("P1_SEMESTER_PLANNER", raising=False)

    def boom(*a, **kw):
        raise ValueError("boom")

    monkeypatch.setattr(macro, "SEMESTER_SOLVER", boom)
    assert w.buddy._macro(sid).planner == "p1_3"
    assert "falls back" in caplog.text or "using the prototype_1_3 planner" in caplog.text


def test_a_seeded_students_core_loop_plan_passes_the_degree_rules_verifier(client, monkeypatch):
    from prototype.api import core_loop_semester as cls
    from prototype.api import programmes

    monkeypatch.delenv("P1_SEMESTER_PLANNER", raising=False)
    w = _world(client)
    sid, plan = _first_with_plan(w)
    profile, states = w.store.profile(sid), w.store.planning_states(sid)
    kg = cls.to_graph(programmes.registered_view(w.kg, profile))
    rules = {**macro.DEFAULT_RULES, **{k: v for k, v in w.buddy.rules.items() if k != "academic_rules"}}
    assert verify_plan(plan, cls.to_profile(profile), kg, cls.to_states(states), rules) == []


def _s037_plan(client, monkeypatch, **changes):
    monkeypatch.delenv("P1_SEMESTER_PLANNER", raising=False)
    w = _world(client)
    proposed = w.profile("S037").model_copy(update=changes)
    plan, _ = w.buddy.prepare_profile(proposed, w.store.planning_states("S037"))
    return w, plan


def test_s037_at_zero_elective_slots_loses_the_open_electives_under_the_core_loop(client, monkeypatch):
    w, base = _s037_plan(client, monkeypatch)
    _, plan = _s037_plan(client, monkeypatch, remaining_open_electives=0)
    assert plan["semester_planner"] == "core_loop"
    cbx = {c for cs in plan["semesters"].values() for c in cs if c.startswith("CBX")}
    assert not cbx
    assert any(c.startswith("CBX") for cs in base["semesters"].values() for c in cs)


def test_s037_at_zero_remaining_credits_is_blocked_nearest_121(client, monkeypatch):
    import pytest

    from prototype.api.engine2 import rule_levers

    monkeypatch.delenv("P1_SEMESTER_PLANNER", raising=False)
    w = _world(client)
    with pytest.raises(rule_levers.RuleBlocked) as err:
        rule_levers.credits(w, "S037", 0, None)
    assert "REMAINING_CREDITS" in str(err.value.args[0])
    assert "121" in str(err.value.args[-1])
