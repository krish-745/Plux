"""T131: refusals leave even the SQL write count unchanged."""

import sqlite3
from contextlib import closing, nullcontext
from dataclasses import replace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from ortools.sat.python import cp_model

from experiments.prototype_1_3 import macro, orchestrator
from experiments.prototype_1_3.graph import Goal
from experiments.prototype_1_3.tests.test_adobe_rehearsal import SID, placed, setup_world
from experiments.prototype_1_3.verify import verify_plan
from prototype.api import main, onboarding, proposals, tools
from prototype.api.engine2 import levers_router


def snapshot(world):
    db = world.store.db
    return db.total_changes, [
        db.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall()
        for table in ("students", "plan_versions", "student_skill_state", "evidence_log")
    ]


def assert_blocked(out, rule, nearest, **hints):
    assert out["error"] == "blocked", out
    assert set(out["detail"]) == {"blocked_by", "rule_text", "nearest"} | hints.keys()
    assert rule in out["detail"]["blocked_by"]
    assert out["detail"]["rule_text"]
    assert out["detail"]["nearest"] == nearest
    assert {key: out["detail"][key] for key in hints} == hints


def assert_verified(world, plan, **profile_updates):
    p = world.profile(SID).model_copy(update=profile_updates)
    assert verify_plan(plan, p, world.kg, world.states(SID), world.buddy.rules) == []


@pytest.fixture(params=["check_change", "propose_change"])
def refused_tool(request, tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, hours_fixture=True)
    world.buddy.initial_plan(SID)
    world.kg.goals["GOAL_SDE"] = Goal("GOAL_SDE", "Software developer", {}, {}, [])
    ctx = tools.Ctx(w=world, sid=SID, origin="student_request")
    monkeypatch.setattr(proposals, "create", lambda *_, **__: pytest.fail("blocked request reached the writer"))
    # Dispatch always logs audit telemetry. Keep that log outside the engine's no-write assertion.
    audit = Mock()
    monkeypatch.setattr(tools.db, "cursor", lambda: nullcontext(audit))

    def run(kind, payload):
        before = snapshot(world)
        args = {"kind": kind, "payload": payload}
        if request.param == "propose_change":
            args["reason"] = "Requested by the student"
        out = tools.run(ctx, request.param, args)
        assert snapshot(world) == before
        assert ctx.proposal is None
        return out

    return run


def assert_plux_refusal(out):
    assert set(out) == {"error", "detail", "say"}, out
    assert out["error"] == "blocked"
    assert out["say"] == "explain why in plain words and offer the nearest valid option, or ask what they'd accept"


def test_plux_impossible_week_asks_for_actual_hours(refused_tool):
    out = refused_tool("set_hours", {"hours_per_week": 200})
    detail = out["detail"]
    assert detail["blocked_by"] == "WEEKLY_HOURS"
    assert "a week has only 168 hours" in detail["rule_text"].lower()
    assert detail["valid_range"] == [1, 40]
    assert detail["ask"] == "how many hours a week they really have"
    assert detail["nearest"] is None
    assert_plux_refusal(out)


def test_plux_out_of_range_week_offers_verified_hours(refused_tool):
    out = refused_tool("set_hours", {"hours_per_week": 50})
    detail = out["detail"]
    assert detail["blocked_by"] == "WEEKLY_HOURS"
    assert detail["valid_range"] == [1, 40]
    assert detail["nearest"] == "40 hours per week"
    assert_plux_refusal(out)


def test_plux_unknown_goal_lists_the_on_file_goals(refused_tool):
    out = refused_tool("change_goal", {"goal_id": "GOAL_INVENTED"})
    detail = out["detail"]
    assert detail["blocked_by"] == "missing_source"
    assert "no goal 'GOAL_INVENTED' on file" in detail["rule_text"]
    assert detail["nearest"] is None
    assert detail["goals"] == [
        {"goal_id": "SYN_GOAL", "name": "Synthetic goal", "also_called": ""},
        {"goal_id": "GOAL_SDE", "name": "Software developer", "also_called": tools.GOAL_HINTS["GOAL_SDE"]},
    ]
    assert_plux_refusal(out)


@pytest.mark.parametrize("reject_candidate", [False, True])
def test_hours_offer_only_a_verified_budget(tmp_path, monkeypatch, reject_candidate):
    world, _ = setup_world(tmp_path, monkeypatch, hours_fixture=True)
    world.buddy.initial_plan(SID)
    before = snapshot(world)
    ctx = tools.Ctx(w=world, sid=SID)
    if reject_candidate:
        monkeypatch.setattr(orchestrator, "verify_plan", lambda *_: ["candidate rejected"])
    out = tools._Impl.check_change(ctx, "set_hours", {"hours_per_week": 41})
    assert_blocked(out, "WEEKLY_HOURS", None if reject_candidate else "40 hours per week", valid_range=[1, 40])
    assert snapshot(world) == before
    if not reject_candidate:
        world.apply(SID, "set_hours", {"hours_per_week": 40})
        assert_verified(world, world.latest(SID)[1], weekly_hours_available=40)


@pytest.mark.parametrize("reject_candidate", [False, True])
def test_credits_minimum_preserves_registration(tmp_path, monkeypatch, reject_candidate):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=1)
    world.buddy.initial_plan(SID)
    assert world.profile(SID).registered_courses == ["SYN101"]
    before = snapshot(world)
    if reject_candidate:
        monkeypatch.setattr(orchestrator, "verify_plan", lambda *_: ["candidate rejected"])
    out = onboarding.profile_update(world, SID, onboarding.ProfileUpdate(credit_headroom=2))
    assert_blocked(out, "CREDIT_CAP_S1", None if reject_candidate else "3 credits")
    assert snapshot(world) == before
    if not reject_candidate:
        assert_verified(world, world.latest(SID)[1], next_sem_credit_headroom=3)
        assert verify_plan(world.latest(SID)[1],
                           world.profile(SID).model_copy(update={"next_sem_credit_headroom": 2}),
                           world.kg, world.states(SID), world.buddy.rules)


@pytest.mark.parametrize("rule,overrides", [
    ("OPEN_ELECTIVE_SLOTS", {"remaining_open_electives": 0}),
    ("CGPA_BELOW_MIN", {}),
])
def test_eligibility_refusals_name_the_rule(tmp_path, monkeypatch, rule, overrides):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2,
                           minimum=7.5 if rule == "CGPA_BELOW_MIN" else 0)
    world.store.update_profile(world.profile(SID).model_copy(update=overrides))
    world.buddy.initial_plan(SID)
    before = snapshot(world)
    out = world.buddy.request_placement(SID, [macro.Request("SYN101", 2)])
    assert_blocked(out, rule, None)
    assert verify_plan({"semesters": {"2": ["SYN101"]}}, world.profile(SID),
                       world.kg, world.states(SID), world.buddy.rules)
    assert snapshot(world) == before


@pytest.mark.parametrize("reject_candidate", [False, True])
def test_unreachable_goal_keeps_only_a_verified_current_goal(tmp_path, monkeypatch, reject_candidate):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    world.buddy.initial_plan(SID)
    world.kg.courses["SYN999"] = replace(world.kg.courses["SYN101"], code="SYN999", semester=3)
    world.kg.goals["LATER"] = Goal("LATER", "Later goal", {}, {}, [], ["SYN999"])
    before = snapshot(world)
    if reject_candidate:
        monkeypatch.setattr(orchestrator, "verify_plan", lambda *_: ["candidate rejected"])
    out = world.apply(SID, "change_goal", {"goal_id": "LATER"})
    assert_blocked(out, "PLANNING_HORIZON", None if reject_candidate else "Keep Synthetic goal")
    assert snapshot(world) == before
    if not reject_candidate:
        assert_verified(world, world.latest(SID)[1])


@pytest.mark.parametrize("missing_courses", [[], ["MISSING101"]])
def test_unpublished_goal_rules_allow_a_verified_plan(tmp_path, monkeypatch, missing_courses):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    world.buddy.initial_plan(SID)
    world.kg.goals["UNMAPPED"] = Goal("UNMAPPED", "Unmapped goal", {}, {}, [], missing_courses)
    before_version = world.latest(SID)[0]
    out = world.apply(SID, "change_goal", {"goal_id": "UNMAPPED"})
    assert out["valid"], out
    notes = out["notes"]
    assert [note["rule"] for note in notes] == ["goal_planning_map", *missing_courses]
    assert all(note["type"] == "not_published" and "not published" in note["rule_text"] for note in notes)
    version, plan = world.latest(SID)
    assert version == out["version"] == before_version + 1
    assert plan["notes"] == notes
    assert world.profile(SID).goal_id == "UNMAPPED"
    assert_verified(world, plan)


def test_expired_goal_target_keeps_programme_path_and_explains_new_date(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    profile = world.profile(SID).model_copy(update={"weeks_to_target": -4})
    world.store.update_profile(profile)

    out = world.buddy.initial_plan(SID)

    assert "error" not in out, out
    plan = world.latest(SID)[1]
    note = next(note for note in plan["notes"] if note["type"] == "target_passed")
    assert note["rule"] == "target_passed"
    assert "target date has passed" in note["rule_text"].lower()
    assert "new target date" in note["ask"].lower()
    assert any(plan["semesters"].values()) or plan["week"].get("self_study")
    assert_verified(world, plan)


def test_empty_plan_has_a_typed_reason(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    monkeypatch.setattr(orchestrator.micro, "build_week", lambda *_, **__: {"self_study": []})

    plan = world.buddy._compose(SID, macro.MacroResult("OK", {}, {}, []), {}, {})

    assert not any(plan["semesters"].values())
    assert not plan["week"].get("self_study")
    assert any(note["type"] in {"no_plan_items", "target_passed", "not_published"}
               for note in plan["notes"])


def test_registered_course_cgpa_minimum_refuses_profile_edit(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=1, minimum=7.5, cgpa=8)
    world.buddy.initial_plan(SID)
    assert world.profile(SID).registered_courses == ["SYN101"]
    before = snapshot(world)
    out = onboarding.profile_update(world, SID, onboarding.ProfileUpdate(cgpa=7.49))
    assert_blocked(out, "CGPA_BELOW_MIN", None)
    assert snapshot(world) == before


@pytest.mark.parametrize("reject_candidate", [False, True])
def test_offering_unchanged_keeps_reason_and_checks_nearest(tmp_path, monkeypatch, reject_candidate):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2)
    world.buddy.initial_plan(SID)
    assert placed(world.latest(SID)[1]) == {"SYN101": 2}
    assert_verified(world, world.latest(SID)[1])
    before = snapshot(world)
    monkeypatch.setattr(levers_router, "world", lambda: world)
    if reject_candidate:
        monkeypatch.setattr(orchestrator, "verify_plan", lambda *_: ["candidate rejected"])
    with closing(TestClient(main.app)) as client:
        res = client.post(f"/api/engine2/{SID}/levers/offering", json={"course": "SYN101", "value": 1})
    assert res.status_code == 409
    assert_blocked(res.json(), "OFFERED_SYN101", None if reject_candidate else "SYN101 stays in semester 2")
    assert snapshot(world) == before
    with closing(sqlite3.connect(db_file)) as conn:
        assert conn.execute("SELECT student_id FROM students").fetchall() == [(SID,)]


def test_after_horizon_no_placement_or_writes(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=3)
    before = snapshot(world)
    assert_blocked(world.buddy.initial_plan(SID), "PLANNING_HORIZON", None)
    assert snapshot(world) == before


def test_after_horizon_onboarding_does_not_create_student(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=3)
    world.raw = {}
    monkeypatch.setattr(world, "_joined", lambda: [])
    clock_writes = []
    monkeypatch.setattr(world, "set_clock", lambda *args: clock_writes.append(args))
    before = snapshot(world)
    profile = world.profile(SID).model_copy(update={"student_id": "new"})
    out = world.add_student(profile.model_dump(), [
        {"micro": "target", "item_id": "synthetic-check", "correct": False, "minutes": 5},
    ])
    assert_blocked(out, "PLANNING_HORIZON", None)
    assert snapshot(world) == before
    assert not clock_writes


def test_onboarding_saves_accepted_diagnostic_and_plan(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    world.raw = {}
    monkeypatch.setattr(world, "_joined", lambda: [])
    monkeypatch.setattr(world, "set_clock", lambda *_: None)
    profile = world.profile(SID).model_copy(update={"student_id": "new"})
    version = world.add_student(profile.model_dump(), [
        {"micro": "target", "item_id": "synthetic-check", "correct": False, "minutes": 5},
    ])
    assert version == world.latest("new")[0] == 1
    assert [event.item_id for event in world.store.events("new")] == ["synthetic-check"]
    assert verify_plan(world.latest("new")[1], world.profile("new"), world.kg,
                       world.store.planning_states("new"), world.buddy.rules) == []


def test_levers_distinguish_timeout_missing_data_and_infeasibility(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    world.buddy.initial_plan(SID)
    before = snapshot(world)
    monkeypatch.setattr(levers_router, "world", lambda: world)
    path = f"/api/engine2/{SID}/levers"
    with closing(TestClient(main.app)) as client:
        refused = client.post(f"{path}/offering", json={"course": "SYN101", "value": 3})
        missing = client.post(f"{path}/credits", json={"value": 2, "elective_slots": 0})
        monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
        monkeypatch.setattr(macro, "mus", lambda *_: pytest.fail("UNKNOWN entered the conflict explainer"))
        timeout = client.post(f"{path}/offering", json={"course": "SYN101", "value": 2})
    assert refused.status_code == 409
    assert_blocked(refused.json(), "PLANNING_HORIZON", "SYN101 stays in semester 2")
    assert missing.status_code == timeout.status_code == 503
    assert_blocked(missing.json(), "missing_source", None)
    assert_blocked(timeout.json(), "solver_unknown", None)
    assert snapshot(world) == before


def test_student_routes_serialize_refusals_before_change_log(tmp_path, monkeypatch):
    world, _ = setup_world(tmp_path, monkeypatch, course_semester=1)
    world.buddy.initial_plan(SID)
    world.kg.courses["SYN999"] = replace(world.kg.courses["SYN101"], code="SYN999", semester=3)
    world.kg.goals["LATER"] = Goal("LATER", "Later goal", {}, {}, [], ["SYN999"])
    before = snapshot(world)
    monkeypatch.setattr(main.planlog, "record", lambda *_, **__: pytest.fail("blocked change logged"))
    with closing(TestClient(main.app)) as client:
        path = f"/api/students/{SID}"
        for payload, rule, nearest in [
            ({"hours_per_week": 41}, "WEEKLY_HOURS", "40 hours per week"),
            ({"credit_headroom": 2}, "CREDIT_CAP_S1", "3 credits"),
            ({"credit_headroom": -1}, "CREDIT_HEADROOM", "3 credits"),
            ({"credit_headroom": 41}, "CREDIT_HEADROOM", "40 credits"),
            ({"hours_per_week": 41, "credit_headroom": 3}, "WEEKLY_HOURS", "40 hours per week"),
        ]:
            res = client.post(f"{path}/profile", json=payload)
            assert res.status_code == 409, res.text
            assert set(res.json()) == {"error", "detail"}
            assert_blocked(res.json(), rule, nearest)
            assert snapshot(world) == before
        goal = client.post(f"{path}/goal", json={"goal_id": "LATER"})
        assert goal.status_code == 409, goal.text
        assert_blocked(goal.json(), "PLANNING_HORIZON", "Keep Synthetic goal")
        monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
        timeout = client.post(f"{path}/profile", json={"hours_per_week": 7})
        assert timeout.status_code == 503, timeout.text
        assert_blocked(timeout.json(), "solver_unknown", None)
        assert snapshot(world) == before


def test_first_plan_goal_tap_uses_change_log(tmp_path, monkeypatch):
    from prototype.api import memory_store

    world, _ = setup_world(tmp_path, monkeypatch, course_semester=2)
    assert world.store.latest_plan(SID) is None
    calls = []
    monkeypatch.setattr(main.planlog, "record", lambda *_, **kwargs: calls.append(kwargs))
    monkeypatch.setattr(main.views, "change_card", lambda *_: {})
    monkeypatch.setattr(memory_store, "goal_changed", lambda *_: None)
    with closing(TestClient(main.app)) as client:
        res = client.post(f"/api/students/{SID}/goal", json={"goal_id": "SYN_GOAL"})
    assert res.status_code == 200, res.text
    assert res.json()["version"] == world.latest(SID)[0] == 1
    assert res.json()["undo"] is None
    assert len(calls) == 1 and calls[0]["kind"] == "change_goal" and calls[0]["before"] is None
    assert_verified(world, world.latest(SID)[1])
