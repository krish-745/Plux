"""The Adobe student taps must survive a fresh Postgres read and a plan-log undo."""

from contextlib import contextmanager
from threading import RLock

import pytest
from psycopg import sql

from evals.metamorphic.run import check_nearer_exam
from experiments.prototype_1_3 import orchestrator
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan
from prototype.api import control, db, engine, memory_store, planlog, progress
from prototype.api.engine import P1Store

SID = "T130-synthetic"
SCHEMA = "engine_t130_fixture"


@pytest.fixture
def lever(client, monkeypatch):
    topics = {"core": 240, "flex_a": 60, "flex_b": 120}
    graph = KnowledgeGraph({
        "micro": [dict(id=t, name=t, domain="STEM") for t in topics],
        "courses": [dict(code="SYN100", title="Registered core", credits=3, semester=1, semester_offered="Both",
                         course_type="Core", teaches={"core": 1.0}),
                    dict(code="SYN101", title="Synthetic offering", credits=3, semester_offered="Both",
                         course_type="Open_Elective", teaches={"flex_a": 1.0}),
                    dict(code="SYN999", title="Later offering", credits=3, semester=5, semester_offered="Odd",
                         course_type="Open_Elective")],
        "resources": [dict(id=f"exercise_{t}", micro=t, activity="active_exercise", minutes=mins,
                           source="synthetic", passive=False) for t, mins in topics.items()],
        "goals": [dict(id=gid, name=name, targets=dict.fromkeys(ts, 0.9), weights=dict.fromkeys(ts, 1.0),
                       milestones=[], courses=courses) for gid, name, ts, courses in (
            ("SYN_GOAL", "Synthetic goal", list(topics), ["SYN101"]),
            ("ALTERNATE", "Alternate learning goal", ["core"], ["SYN101"]),
            ("LATER", "Later goal", [], ["SYN999"]),
        )],
        "milestones": [],
    })
    w = object.__new__(engine.World)
    w.kg, w.lock, w.resetting, w._event_id = graph, RLock(), False, 0
    w.seed_ids, w.raw = [SID], {SID: {}}
    w.store = P1Store(graph, Calibration(), schema=SCHEMA)
    w.buddy = Buddy(w.store)
    profile = StudentProfile(student_id=SID, programme="synthetic", year=1, cgpa=8, goal_id="SYN_GOAL",
                             registered_courses=["SYN100"], current_semester=1, last_semester=3,
                             weekly_hours_available=8)
    store = w.store
    store.add_student(profile)
    store.db.commit()
    w.set_clock(SID, 0)
    w._at(SID)
    assert w.buddy.initial_plan(SID)["changed"]
    monkeypatch.setattr(engine, "_world", w)
    try:
        yield client, w, SID
    finally:
        store.db.close()
        with db.cursor() as cur:
            cur.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(SCHEMA)))
            for table in ("p1_clock", "p1_plan_meta", "p1_proposals", "p1_memory", "p1_memory_log"):
                cur.execute(sql.SQL("DELETE FROM {} WHERE student_id=%s").format(sql.Identifier(table)), (SID,))


@contextmanager
def reloaded(w, sid):
    store = P1Store(w.kg, w.store.calib, schema=SCHEMA)
    try:
        store.now_days = w.clock(sid)
        profile, latest, ledger = store.profile(sid), store.latest_plan(sid), store.events(sid)
        assert verify_plan(latest[1], profile, w.kg, store.planning_states(sid), w.buddy.rules) == []
        assert w.buddy.llm is None
        yield profile, latest, ledger
    finally:
        store.db.close()


def snapshot(w, sid):
    with reloaded(w, sid) as row:
        return row


def tap(client, sid, kind, **body):
    response = client.post(f"/api/students/{sid}/levers/{kind}", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def logged(sid, out):
    assert out["changed"] and out["undo"] == {"version": out["version"]}
    row = planlog.meta(sid)[out["version"]]
    assert row["origin"] == "student_ui" and row["control"] == "apply_undo"
    return row


def undo(client, sid, edited_version):
    result = client.post(f"/api/students/{sid}/plan-log/{edited_version}/put-back").raise_for_status().json()
    if result["status"] == "proposed":
        result = client.post(f"/api/students/{sid}/proposals/{result['id']}/approve").raise_for_status().json()
    assert result["status"] == "applied", result
    assert planlog.meta(sid)[edited_version]["reverted_by"] == result["version"]


@pytest.mark.parametrize("kind,payload,before,inverse", [
    ("set_hours", {"hours_per_week": 4}, {"weekly_hours_available": 8}, ("set_hours", {"hours_per_week": 8})),
    ("change_goal", {"goal_id": "new"}, {"goal_id": "old"}, ("change_goal", {"goal_id": "old"})),
    ("reject_course", {"code": "C"}, {}, ("restore_course", {"code": "C"})),
    ("restore_course", {"code": "C"}, {}, ("reject_course", {"code": "C"})),
    ("choose_option", {"topic": "t", "choice": "A"}, {}, ("clear_option", {"topic": "t", "goal_id": None})),
    ("clear_option", {"topic": "t"}, {}, (None, "To choose again, pick an option on your plan.")),
])
def test_existing_student_controls_and_inverses(kind, payload, before, inverse, monkeypatch):
    row = dict(kind=kind, payload=payload, inputs_before=before, control="apply_undo", origin="student_ui")
    monkeypatch.setattr(planlog, "meta", lambda _: {2: row})
    assert control.decide(kind, "student_ui") == ("apply_undo", [])
    assert control.decide(kind, "evidence") == ("log_only", [])
    assert planlog.inverse_of(SID, 2) == inverse


def test_study_time_tap_persists_and_undoes(lever):
    client, w, sid = lever
    before, (v, original), evidence = snapshot(w, sid)
    outputs = []
    for _ in range(2):
        out = tap(client, sid, "study_time", value=0.5)
        profile, (version, plan), ledger = snapshot(w, sid)
        assert profile == before.model_copy(update={"weekly_hours_available": before.weekly_hours_available / 2})
        assert version > v and out["version"] == version and out["plan"] == plan
        assert ledger == evidence and all(plan[key] == value for key, value in original.items() if key != "week")
        assert plan["week"]["budget_minutes"] == original["week"]["budget_minutes"] / 2
        assert {block["micro"] for block in plan["week"]["blocks"]} == {"core"}
        assert "weekly hours" in out["change"]["reason"].lower()
        logged(sid, out)
        outputs.append(plan)
        undo(client, sid, version)
        restored, (_, undone_plan), undone_evidence = snapshot(w, sid)
        assert (restored, undone_plan, undone_evidence) == (before, original, evidence)
    assert outputs[0] == outputs[1]


def test_goal_tap_persists_undoes_and_rechecks_memory(lever):
    client, w, sid = lever
    w.submit_block(sid, "core", [{"item": {"id": "exercise_core", "activity": "active_exercise", "minutes": 240},
                                 "correct": True, "attempts": 1, "minutes": 3}])
    before, (_, original), evidence = snapshot(w, sid)
    assert evidence
    alternate = "ALTERNATE"
    memory, error = memory_store.add(sid, {"type": "goals", "name": "Career focus", "description": "Study AI"})
    assert memory is not None, error
    out = tap(client, sid, "goal", value=alternate)
    profile, (version, plan), ledger = snapshot(w, sid)
    assert profile == before.model_copy(update={"goal_id": alternate}) and ledger == evidence
    assert plan["goal_id"] == alternate and out["plan"] == plan
    assert w.kg.goals[alternate].name in out["change"]["reason"]
    logged(sid, out)
    memories = client.get(f"/api/students/{sid}/memory").raise_for_status().json()
    assert any(m["id"] == memory["id"] for m in memories["proposed"])
    undo(client, sid, version)
    restored, (_, undone_plan), undone_evidence = snapshot(w, sid)
    assert (restored, undone_plan, undone_evidence) == (before, original, evidence)


def test_impossible_goal_tap_leaves_verified_current_plan(lever):
    client, w, sid = lever
    before = snapshot(w, sid)
    metadata = planlog.meta(sid)
    response = client.post(f"/api/students/{sid}/levers/goal", json={"value": "LATER"})
    assert response.status_code == 409, response.text
    assert response.json()["error"] == "blocked"
    detail = response.json()["detail"]
    assert detail["blocked_by"] == "PLANNING_HORIZON" and detail["nearest"]
    assert (snapshot(w, sid), planlog.meta(sid)) == (before, metadata)


def test_offering_tap_persists_placement_and_undoes(lever):
    client, w, sid = lever
    before, (_, original), evidence = snapshot(w, sid)
    term = 3 if "SYN101" not in original["semesters"].get("3", []) else 2
    plans = []
    for _ in range(2):
        out = tap(client, sid, "offering", course="SYN101", value=term)
        profile, (version, plan), ledger = snapshot(w, sid)
        assert profile == before.model_copy(update={"placement_requests": {"SYN101": term}})
        assert out["plan"] == plan and ledger == evidence
        assert "SYN101" in plan["semesters"][str(term)]
        assert all(plan[key] == original[key] for key in ("standing", "goal_id", "options", "decisions"))
        for semester in set(plan["semesters"]) | set(original["semesters"]):
            assert set(plan["semesters"].get(semester, [])) - {"SYN101"} == (
                set(original["semesters"].get(semester, [])) - {"SYN101"}
            )
        assert f"semester {term}" in out["change"]["reason"]
        logged(sid, out)
        plans.append(plan)
        refused = client.post(f"/api/students/{sid}/levers/offering", json={"course": "SYN101", "value": 99})
        assert refused.status_code == 409 and "HORIZON" in refused.json()["detail"]["blocked_by"]
        assert snapshot(w, sid) == (profile, (version, plan), ledger)
        undo(client, sid, version)
        restored, (_, undone_plan), undone_evidence = snapshot(w, sid)
        assert (restored, undone_plan, undone_evidence) == (before, original, evidence)
    assert plans[0] == plans[1]


@pytest.mark.parametrize("count,score", [(1, 0.1), (3, 0.95)])
def test_skill_score_tap_persists_replayed_evidence_and_undoes(lever, count, score):
    client, w, sid = lever
    before, (_, original), evidence = snapshot(w, sid)
    states = w.store.states(sid)
    plans = []
    for _ in range(2):
        out = tap(client, sid, "skill_score", skill="flex_a", value=score,
                  source="stronger evidence" if count == 3 else "assessment")
        profile, (version, plan), ledger = snapshot(w, sid)
        assert profile == before and out["plan"] == plan
        assert ledger[:len(evidence)] == evidence
        assert [(e.node_id, e.raw_score) for e in ledger[len(evidence):]] == [("flex_a", score * 100)] * count
        assert w.store.states(sid) == w.store.replayed_states(profile)
        assert all(w.store.states(sid)[t] == states[t] for t in states if t != "flex_a")
        assert w.store.states(sid)["flex_a"] != states["flex_a"]
        assert all(plan[key] == original[key] for key in ("semesters", "programme", "standing", "goal_id"))
        assert f"{score:.0%}" in out["change"]["reason"] and "flex_a" in out["change"]["reason"]
        logged(sid, out)
        plans.append(plan)
        undo(client, sid, version)
        restored, (_, undone_plan), undone_evidence = snapshot(w, sid)
        assert (restored, undone_plan, undone_evidence) == (before, original, evidence)
        assert w.store.states(sid) == states
    assert plans[0] == plans[1]


def test_unpublished_credit_lever_changes_nothing(lever):
    client, w, sid = lever
    before = snapshot(w, sid), planlog.meta(sid), w.clock(sid)
    path = f"/api/students/{sid}/levers/credits"
    for _ in range(2):
        response = client.post(path, json={"value": 0.5, "elective_slots": 0})
        assert response.status_code == 503, response.text
        body = response.json()
        assert body["error"] == "blocked" and body["detail"]["blocked_by"] == "missing_source"
        assert "T033" in body["detail"]["rule_text"] and "not published" in body["detail"]["rule_text"]
        assert body["detail"]["nearest"] is None
        assert (snapshot(w, sid), planlog.meta(sid), w.clock(sid)) == before


def test_weak_mock_opens_sprint_and_strong_mock_ends_it(lever):
    _, w, sid = lever
    before, (_, old), _ = snapshot(w, sid)
    grades = [dict(micro="core" if n >= 2 else "flex_a", item={"id": f"quiz{n}", "activity": "quiz_item"},
                   correct=n < 2, minutes=1) for n in range(5)]
    out = w.submit_mock(sid, grades)
    saved, (version, plan), _ = snapshot(w, sid)
    assert version == out["version"] and saved.last_mock_score == 0.4
    assert plan["week"]["mode"] == "sprint" and plan["week"]["sprint_reason"] == "weak_mock"
    # A weak mock keeps all equally weighted exam targets in the sprint.
    assert set(b["micro"] for b in plan["week"]["blocks"]) == {"core", "flex_a", "flex_b"}
    assert plan["semesters"] == old["semesters"] and saved.goal_id == before.goal_id
    assert "40%" in out["delta"]["trigger_reason"]
    w.submit_mock(sid, [{**grade, "correct": True} for grade in grades], exam=False)
    assert snapshot(w, sid)[1][1]["week"]["mode"] == "sprint"
    w.submit_mock(sid, [{**grade, "correct": True} for grade in grades])
    restored, (_, plan), _ = snapshot(w, sid)
    assert restored.last_mock_score == 1 and "mode" not in plan["week"]


def test_exam_date_sprint_has_a_persisted_boundary_and_far_control(lever):
    client, w, sid = lever
    w.buddy.rules["sprint_trigger"] = "days_to_exam"
    for days, expected in ((11, False), (10, True), (0, True), (None, False)):
        out = tap(client, sid, "exam_date", value=days)
        profile, (version, plan), _ = snapshot(w, sid)
        assert profile.exam_date == days and version == out["version"] and out["plan"] == plan
        assert (plan["week"].get("mode") == "sprint") == expected
        assert check_nearer_exam(w, sid, {"days_until_exam": 10})["status"] == ("PASS" if expected else "FAIL")
        if expected:
            assert plan["week"]["sprint_reason"] == "days_to_exam"
    tap(client, sid, "exam_date", value=11)
    assert w.advance(sid, 1) == 1
    assert snapshot(w, sid)[1][1]["week"]["mode"] == "sprint"
    assert w.advance(sid, 11) == 12
    assert "mode" not in snapshot(w, sid)[1][1]["week"]


def test_assessment_arms_change_belief_without_awarding_proof(lever):
    client, w, sid = lever
    before = snapshot(w, sid)
    mastery = []
    for score, source in ((0.1, "assessment"), (0.95, "stronger evidence")):
        out = tap(client, sid, "skill_score", skill="flex_a", value=score, source=source)
        state = w.store.states(sid)["flex_a"]
        assert not state.proficiency_demonstrated and not state.passed_items
        mastery.append(state.p_mastery)
        undo(client, sid, out["version"])
        profile, (_, plan), evidence = snapshot(w, sid)
        assert (profile, plan, evidence) == (before[0], before[1][1], before[2])
    assert mastery[1] > mastery[0]


def test_assessment_verification_refusal_rolls_back_evidence(lever, monkeypatch):
    client, w, sid = lever
    before = snapshot(w, sid), w.store.states(sid), planlog.meta(sid)
    with monkeypatch.context() as fixture:
        fixture.setattr(orchestrator, "verify_plan", lambda *_: ["fixture refused the candidate"])
        response = client.post(f"/api/students/{sid}/levers/skill_score", json={"skill": "flex_a", "value": 0.1})
    assert response.status_code == 409 and response.json()["detail"]["blocked_by"] == "plan_invalid"
    assert (snapshot(w, sid), w.store.states(sid), planlog.meta(sid)) == before


def test_reported_assessment_earns_no_activity_and_a_real_answer_still_does(lever):
    client, w, sid = lever
    tap(client, sid, "skill_score", skill="flex_a", value=0.95, source="stronger evidence")
    after_report = progress.compute(w, sid)
    assert after_report["points"] == after_report["streak"] == 0
    assert not after_report["studied_today"]
    w.submit_block(sid, "core", [{"item": {"id": "exercise_core", "activity": "active_exercise", "minutes": 240},
                                 "correct": True, "attempts": 1, "minutes": 3}])
    after_answer = progress.compute(w, sid)
    assert after_answer["points"] > 0 and after_answer["streak"] == 1
    assert after_answer["studied_today"]
