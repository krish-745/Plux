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
