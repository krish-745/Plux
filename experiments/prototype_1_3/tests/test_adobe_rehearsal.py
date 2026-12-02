"""Offline probes of 6.4. Use a file-backed engine Store in place of P1Store."""

import json
import sqlite3
import threading
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from ortools.sat.python import cp_model

from experiments.prototype_1_3 import coverage, macro, transcript_rules
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan
from prototype.api import admin_edit, engine, explain, main, planlog, views


SID = "synthetic"


def setup_world(tmp_path, monkeypatch, *, course_semester=None, minimum=0, cgpa=7.49,
                cgpa_known=True, hours_fixture=False, mandatory_course=False, store_factory=None):
    topics = ["core", "flex_a", "flex_b"] if hours_fixture else ["target"]
    course = (
        [dict(code="SYN101", title="Synthetic offering", credits=3, semester=course_semester,
              semester_offered="Both", course_type="Open_Elective", min_cgpa=minimum,
              teaches={"target": 1.0})] if course_semester else []
    )
    if mandatory_course:
        course.append(dict(code="SYN100", title="Synthetic core", credits=3, semester=1,
                           semester_offered="Both", course_type="Core", teaches={"core": 1.0}))
    resources = [
        dict(id=f"exercise_{topic}", micro=topic, activity="active_exercise", minutes=mins,
             source="synthetic", passive=False)
        for topic, mins in zip(topics, [240, 60, 120], strict=True)
    ] if hours_fixture else []
    graph = KnowledgeGraph({
        "micro": [{"id": t, "name": t, "domain": "STEM"} for t in topics],
        "courses": course,
        "resources": resources,
        "goals": [dict(id="SYN_GOAL", name="Synthetic goal", targets=dict.fromkeys(topics, 0.9),
                       weights=dict.fromkeys(topics, 1.0), milestones=[], courses=[c["code"] for c in course])],
        "milestones": [],
        "programme": "synthetic" if mandatory_course else None,
    })
    db_file = tmp_path / "local-engine.sqlite"
    if store_factory is None:
        store = Store(graph, Calibration(), db_file)
        store.db.close()
        store.db = sqlite3.connect(db_file, check_same_thread=False)
    else:
        store = store_factory(graph, Calibration())
    profile = StudentProfile(student_id=SID, programme="synthetic", year=1, cgpa=cgpa,
                             cgpa_known=cgpa_known, goal_id="SYN_GOAL", current_semester=1,
                             last_semester=2, weekly_hours_available=8)
    store.add_student(profile)
    store.db.commit()
    world = object.__new__(engine.World)
    world.store, world.kg, world.buddy = store, graph, Buddy(store)
    world.lock = threading.RLock()
    world.resetting = False
    monkeypatch.setattr(engine.World, "student_ids", property(lambda _: [SID]))
    monkeypatch.setattr(engine.World, "clock", lambda *_: 0.0)
    monkeypatch.setattr(main, "world", lambda: world)
    monkeypatch.setattr(explain, "world", lambda: world)
    monkeypatch.setattr(admin_edit, "world", lambda: world)
    monkeypatch.setattr(admin_edit, "sync", lambda *_: None)
    monkeypatch.setattr(planlog, "record", lambda *_, **__: None)
    monkeypatch.setattr(views, "cached", lambda *_: None)
    monkeypatch.setattr(views.feedback, "get", lambda *_: None)
    monkeypatch.setattr(views.kg_read, "course_names", lambda: {})

    def audit(w, source, kind, target, what, before, after, replans):
        return {"what": what, "before": before, "after": after,
                "students_replanned": sum(r["status"] == "replanned" for r in replans.values())}

    monkeypatch.setattr(admin_edit, "_audit", audit)
    world._at(SID)
    return world, db_file


def read_plan(db_file):
    with closing(sqlite3.connect(db_file)) as conn:
        row = conn.execute(
            "SELECT version, plan_json, delta_json FROM plan_versions WHERE student_id=? "
            "ORDER BY version DESC LIMIT 1", (SID,),
        ).fetchone()
    return (row[0], json.loads(row[1]), json.loads(row[2])) if row else None


def verify(world, plan):
    return verify_plan(plan, world.profile(SID), world.kg, world.states(SID), world.buddy.rules)


def placed(plan):
    return {code: int(term) for term, codes in plan["semesters"].items() for code in codes}


def test_a1_binding_hours_only(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, hours_fixture=True)
    world.buddy.initial_plan(SID)
    v, before, _ = read_plan(db_file)
    before_inputs = world.profile(SID), world.store.events(SID), world.states(SID)
    assert before["week"]["minutes"] == 420
    with closing(TestClient(main.app)) as client:
        response = client.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": 5})
        card = client.get(f"/api/students/{SID}/changes/{v + 1}")
    assert response.status_code == 200, response.text
    assert card.status_code == 200, card.text
    version, after, delta = read_plan(db_file)
    assert version == v + 1
    assert after["week"]["minutes"] == after["week"]["budget_minutes"] == 300
    assert {b["micro"] for b in after["week"]["blocks"]} == {"core", "flex_a"}
    assert after["week"]["deferred"] == ["flex_b"]
    assert {k for k in before if before[k] != after[k]} == {"week"}
    assert world.profile(SID) == before_inputs[0].model_copy(update={"weekly_hours_available": 5})
    assert (world.store.events(SID), world.states(SID)) == before_inputs[1:]
    assert verify(world, after) == []
    assert card.json()["reason"] == delta["trigger_reason"]
    print("A1", v, version, before["week"]["minutes"], after["week"]["minutes"], card.json()["reason"],
          response.json()["audit"]["what"])


def test_a1_nonbinding_and_invalid(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, hours_fixture=True)
    world.buddy.initial_plan(SID)
    version, before, _ = read_plan(db_file)
    with closing(TestClient(main.app)) as client:
        assert client.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": 7.5}).status_code == 200
        saved = read_plan(db_file)
        assert client.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": 0}).status_code == 422
    assert saved == read_plan(db_file)
    assert saved[0] == version + 1
    assert saved[1]["week"] == {**before["week"], "budget_minutes": 450}
    assert verify(world, saved[1]) == []


def test_a1_mandatory_topic_should_win_over_flexible_work(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, hours_fixture=True, mandatory_course=True)
    world.buddy.initial_plan(SID)
    _, before, _ = read_plan(db_file)
    assert before["week"]["minutes"] == 420
    assert placed(before) == {"SYN100": 1}
    assert next(b for b in before["week"]["blocks"] if b["micro"] == "core")["reason"] == "COURSE_PATH"
    with closing(TestClient(main.app)) as client:
        response = client.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": 5})
    assert response.status_code == 200, response.text
    _, after, _ = read_plan(db_file)
    assert placed(after) == placed(before)
    assert verify(world, after) == []
    micros = [b["micro"] for b in after["week"]["blocks"]]
    print("A1 academic topic", after["week"]["minutes"], micros, after["week"]["deferred"])
    assert "core" in micros, "240 mandatory minutes and 60 flexible minutes fit in the edited 300-minute budget"


@pytest.mark.parametrize("start,edit,eligible", [(7.49, 7.50, True), (7.49, 7.51, True), (7.51, 7.49, False)])
def test_a3_inclusive_boundary(tmp_path, monkeypatch, start, edit, eligible):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2, minimum=7.5, cgpa=start)
    world.buddy.initial_plan(SID)
    profile, evidence = world.profile(SID), world.store.events(SID)
    version, baseline, _ = read_plan(db_file)
    assert ("SYN101" in placed(baseline)) == (start >= 7.5)
    with closing(TestClient(main.app)) as client:
        response = client.post(f"/api/students/{SID}/profile", json={"cgpa": edit})
    assert response.status_code == 200, response.text
    saved_version, plan, delta = read_plan(db_file)
    assert saved_version == version + 1
    assert ("SYN101" in placed(plan)) == eligible
    assert (plan["excluded"].get("SYN101") == "CGPA_BELOW_MIN (7.49 < 7.5)") is not eligible
    assert verify(world, plan) == []
    assert world.profile(SID) == profile.model_copy(update={"cgpa": edit})
    assert world.store.events(SID) == evidence
    assert response.json()["change"]["reason"] == delta["trigger_reason"]
    print("A3", start, edit, eligible, plan["excluded"], delta["trigger_reason"])


@pytest.mark.parametrize("placeholder", [0.0, 8.5])
def test_a3_unknown_does_not_use_placeholder(tmp_path, monkeypatch, placeholder):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2, minimum=7.5,
                                 cgpa=placeholder, cgpa_known=False)
    world.buddy.initial_plan(SID)
    _, plan, _ = read_plan(db_file)
    reason = "CGPA_UNKNOWN (min_cgpa 7.5)"
    assert "SYN101" not in placed(plan)
    assert plan["excluded"]["SYN101"] == reason
    assert verify(world, plan) == []
    assert verify(world, {"semesters": {"2": ["SYN101"]}}) == [f"SYN101: {reason}"]

    profile = world.profile(SID)
    requested = macro.solve_macro(profile, world.kg.goals[profile.goal_id], world.kg, world.states(SID),
                                  requests=[macro.Request("SYN101", 2)])
    assert requested.status == "INFEASIBLE_RELAXED"
    assert f"SYN101: {reason}" in requested.mus
    assert requested.dropped_requests == ["USER_PLACE_SYN101_S2"]

    with closing(TestClient(main.app)) as client:
        response = client.get(f"/api/students/{SID}/plan/semester")
    assert response.status_code == 200, response.text
    semester = response.json()
    assert semester["standing"] == {"level": "unknown"}
    assert semester["excluded"]["SYN101"] == reason
    assert semester["coverage"]["limits"] == [
        {"course": "SYN101", "reason": reason, "topics": ["target"], "needs_cgpa": 7.5, "cgpa": None}
    ]
    explanation = coverage.statement(plan["coverage"])
    assert "needs a CGPA of at least 7.5 (your CGPA is unknown)" in explanation
    assert "The catalogue has nothing" not in explanation

    assert profile.cgpa_known is False
    assert transcript_rules.near_floor(profile) is None
    assert transcript_rules.extra_credit_limit(profile, profile.next_sem_credit_headroom) == (
        profile.next_sem_credit_headroom
    )
    assert transcript_rules.open_elective_limit(profile) == profile.remaining_open_electives


def test_a3_unknown_allows_ungated_courses(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2, cgpa=0, cgpa_known=False)
    world.buddy.initial_plan(SID)
    _, plan, _ = read_plan(db_file)
    assert placed(plan) == {"SYN101": 2}
    assert verify(world, plan) == []


@pytest.mark.parametrize("edit,eligible", [(0.0, False), (7.49, False), (7.4999999, False),
                                          (7.50, True), (7.51, True)])
def test_a3_disclosed_cgpa_replans_at_stored_precision(tmp_path, monkeypatch, edit, eligible):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2, minimum=7.5,
                                 cgpa=0, cgpa_known=False)
    world.buddy.initial_plan(SID)
    version, _, _ = read_plan(db_file)
    with closing(TestClient(main.app)) as client:
        response = client.post(f"/api/students/{SID}/profile", json={"cgpa": edit})
    assert response.status_code == 200, response.text
    profile = world.profile(SID)
    assert (profile.cgpa, profile.cgpa_known) == (edit, True)
    saved_version, plan, _ = read_plan(db_file)
    assert saved_version == version + 1
    assert ("SYN101" in placed(plan)) == eligible
    assert plan["excluded"].get("SYN101") == (None if eligible else f"CGPA_BELOW_MIN ({edit} < 7.5)")
    assert verify(world, plan) == []
    assert verify(world, {"semesters": {"2": ["SYN101"]}}) == ([] if eligible else ["SYN101 needs CGPA 7.5"])


def test_a8_first_plan_positive(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2)
    assert read_plan(db_file) is None
    world.buddy.initial_plan(SID)
    version, plan, delta = read_plan(db_file)
    assert version == 1
    assert placed(plan) == {"SYN101": 2}
    assert verify(world, plan) == []
    print("A8 first plan", version, placed(plan), delta["trigger_reason"])


def test_a8_after_horizon_is_a_typed_nonplan(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=3)
    assert read_plan(db_file) is None
    p = world.profile(SID)
    diagnostic = macro.solve_macro(p, world.kg.goals[p.goal_id], world.kg, world.states(SID),
                                   requests=[macro.Request("SYN101", 2)])
    assert diagnostic.status == "INFEASIBLE_RELAXED"
    assert diagnostic.dropped_requests
    outcome = world.buddy.initial_plan(SID)
    assert outcome["error"] == "blocked"
    assert outcome["detail"]["blocked_by"] == "PLANNING_HORIZON"
    assert outcome["detail"]["nearest"] is None
    assert read_plan(db_file) is None


def test_a8_unknown_solver_status_is_not_infeasibility(tmp_path, monkeypatch):
    world, db_file = setup_world(tmp_path, monkeypatch, course_semester=2)
    before = world.profile(SID), world.store.events(SID), world.store.db.total_changes
    monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
    monkeypatch.setattr(macro, "mus", lambda *_: pytest.fail("UNKNOWN entered the conflict explainer"))
    assert world.buddy.initial_plan(SID) == {
        "error": "blocked",
        "detail": {"blocked_by": "solver_unknown", "rule_text": "The planner ran out of time. Try again.",
                   "nearest": None},
    }
    assert read_plan(db_file) is None
    assert (world.profile(SID), world.store.events(SID), world.store.db.total_changes) == before
