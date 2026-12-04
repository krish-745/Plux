"""T134 contracts against the PostgreSQL-backed live engine."""

import time
from dataclasses import replace
from types import SimpleNamespace

import pytest

from experiments.prototype_1_3.schemas import AssessmentProof, EvidenceEvent
from experiments.prototype_1_3.triggers import T5


LAB = "/api/admin/lab"
STUDENT = "S028"
OTHER = "S026"


def test_admin_lab_routes_are_published():
    from prototype.api.main import app

    routes = {"readiness", "snapshot", "plan-diff", "first-week", "presets/{preset}", "lever-suite",
              "simulate", "simulate/{scenario_id}", "bank", "bank/coverage", "proof-rule"}
    assert {f"{LAB}/{path}" for path in routes} <= app.openapi()["paths"].keys()


def payload(response, status=200):
    body = response.json()
    error = body.get("detail", str(body)[:500]) if isinstance(body, dict) else str(body)[:500]
    assert response.status_code == status, error
    return body


@pytest.mark.parametrize("preset", ["confident", "d017"])
def test_admin_lab_proof_rule_describes_the_running_preset(monkeypatch, preset):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from experiments.prototype_1_3 import settings
    from experiments.prototype_1_3.kt_engine import GATE_N
    from prototype.api import admin_lab

    monkeypatch.setattr(admin_lab, "world", lambda: SimpleNamespace(preset=preset))
    app = FastAPI()
    app.include_router(admin_lab.router)
    with TestClient(app) as http:
        rule = payload(http.get(f"{LAB}/proof-rule"))

    assert rule["preset"] == preset
    assert rule["rule_text"]
    assert rule["topics"] == []
    if preset == "confident":
        assert rule["params"] == {
            "CONF_Z": settings.CONF_Z, "CONF_BAR": settings.CONF_BAR,
            "CONF_PRIOR_VAR": settings.CONF_PRIOR_VAR, "CONF_DRIFT_PER_DAY": settings.CONF_DRIFT_PER_DAY,
            "distinct_passes_needed": 2, "latest_not_miss": True,
        }
    else:
        assert rule["rule"] == "D017"
        assert rule["params"] == rule["gates"] == {
            "checks_needed": GATE_N, "distinct_passes_needed": 2,
            "latest_not_miss": True, "ability_needed": settings.ELO_PROVEN,
        }
        assert rule["shadow"] == {"fast_k": "not in this build"}


@pytest.fixture
def isolated_student(client, monkeypatch):
    from prototype.api.engine import world

    w = world()
    sid = w.copy(STUDENT, "t134tests")
    monkeypatch.setattr(w, "seed_ids", [*w.seed_ids, sid])
    try:
        yield w, sid
    finally:
        w.drop(sid)


def test_admin_lab_readiness_contract(client):
    actual = payload(client.get(f"{LAB}/readiness", params={"student_id": STUDENT}))
    live = payload(client.get(f"/api/students/{STUDENT}/model"))["readiness"]
    assert actual == live
    assert 0 <= actual["proven_share"] <= 1
    payload(client.get(f"{LAB}/readiness", params={"student_id": "unknown"}), 404)


def test_admin_lab_snapshot_and_existing_diff_contract(client):
    snapshot = payload(client.get(f"{LAB}/snapshot", params={"student_id": STUDENT}))
    version = snapshot["version"]
    assert snapshot["student_id"] == STUDENT
    assert snapshot["weekly_hours"] > 0
    assert snapshot["plan"]["goal_id"] == snapshot["readiness"]["goal_id"]
    assert snapshot["estimates"]["weeks_required"]["status"] == "not_computed"
    diff = payload(client.get(f"{LAB}/plan-diff", params={"student_id": STUDENT, "a": version, "b": version}))
    assert diff["a"] == diff["b"]
    assert not diff["goal_changed"]


def test_admin_lab_goal_import_uses_only_the_selected_persona(client):
    from prototype.api.engine import world

    w = world()
    source = (w.profile(STUDENT), w.latest(STUDENT), w.store.events(STUDENT))
    other = (w.profile(OTHER), w.latest(OTHER), w.store.events(OTHER))
    body = {"student_id": STUDENT, "goal_id": other[0].goal_id}
    payload(client.post(f"{LAB}/presets/goal", json={**body, "other_student_id": OTHER}), 422)
    preview = payload(client.post(f"{LAB}/presets/goal", json=body))
    assert preview["status"] == "preview"
    assert preview["before"]["readiness"]["goal_id"] == source[0].goal_id
    assert preview["after"]["readiness"]["goal_id"] == other[0].goal_id
    assert preview["after"]["student_id"] == STUDENT
    assert preview["before"]["weekly_hours"] == preview["after"]["weekly_hours"] == source[0].weekly_hours_available
    assert len(w.store.events(STUDENT)) == len(source[2])
    assert (w.profile(STUDENT), w.latest(STUDENT), w.store.events(STUDENT)) == source
    assert (w.profile(OTHER), w.latest(OTHER), w.store.events(OTHER)) == other


def test_admin_lab_hours_preset_and_lever_suite_contract(client):
    params = {"student_id": STUDENT}
    before = payload(client.get(f"{LAB}/snapshot", params=params))
    preview = payload(client.post(f"{LAB}/presets/hours", json=params))
    assert preview["status"] == "preview"
    assert preview["after"]["weekly_hours"] == before["weekly_hours"] / 2
    assert preview["diff"]["trigger_code"] == T5
    assert payload(client.get(f"{LAB}/snapshot", params=params)) == before
    result = payload(client.post(f"{LAB}/lever-suite", json={"cases": [
        {**params, "preset": "hours"}, {"student_id": OTHER, "preset": "new"},
    ]}))
    assert [(r["student_id"], r["preset"], r["result"]) for r in result["rows"]] == [
        (STUDENT, "hours", "pass"), (OTHER, "new", "pass"),
    ]


def add_answer(w, sid, topic, item_id, seq):
    return w.store.append_event(EvidenceEvent(
        event_id=0, student_id=sid, node_id=topic, item_id=item_id,
        signal_type="diagnostic_quiz", raw_score=100, attempts=1,
        time_spent_mins=5, expected_time_mins=5, timestamp_days=seq / 1000,
        proof=AssessmentProof(question_id=item_id, trust="person-checked", eligible=True,
                              strong=True, unseen=True, confident_eligible=True),
    ))[-1]


@pytest.mark.parametrize("preset", ["up", "down"])
def test_admin_lab_score_presets_use_own_assessment_history(client, isolated_student, preset):
    w, sid = isolated_student
    topic = next(iter(w.kg.goals[w.profile(sid).goal_id].targets))
    with w.lock:
        add_answer(w, sid, topic, "t134-score-item", 1)
        event, = w.store.events(sid)
    payload(client.post(f"{LAB}/presets/{preset}", json={"student_id": OTHER, "event_id": event.event_id}), 422)
    preview = payload(client.post(f"{LAB}/presets/{preset}", json={"student_id": sid, "event_id": event.event_id}))
    assert preview["checks"]["readiness_direction"]
    assert preview["after"]["student_id"] == sid
    assert w.store.events(sid) == [event]


def test_admin_lab_course_preset_returns_blocked_rule_and_nearest(client):
    from prototype.api.engine import world

    w = world()
    profile = w.profile(STUDENT)
    before = w.latest(STUDENT)
    course = profile.registered_courses[0]
    answer = payload(client.post(f"{LAB}/presets/course", json={"student_id": STUDENT, "course": course}), 409)
    assert answer["detail"]["blocked_by"]
    assert answer["detail"]["nearest"] == f"Keep plan version {before[0]}."
    assert w.latest(STUDENT) == before


def test_admin_lab_one_question_never_proves_or_jumps_readiness(client, isolated_student, monkeypatch):
    w, sid = isolated_student
    params = {"student_id": sid}
    goal_id = w.profile(sid).goal_id
    goal = w.kg.goals[goal_id]
    states = w.states(sid)
    known, topic = [t for t in goal.targets if not states[t].assessments_taken][:2]
    monkeypatch.setitem(w.kg.goals, goal_id, replace(
        goal, targets={known: goal.targets[known], topic: goal.targets[topic]}, weights={known: 1.0, topic: 1.0},
    ))
    with w.lock:
        for seq in range(1, 101):
            if add_answer(w, sid, known, f"t134-different-{seq}", seq).proficiency_demonstrated:
                break
    before = payload(client.get(f"{LAB}/readiness", params=params))
    assert before["proven_share"] == 0.5
    with w.lock:
        state = add_answer(w, sid, topic, "t134-one-item", seq + 1)
    assert state.assessments_taken == 1
    assert not state.proficiency_demonstrated
    proof = payload(client.get(f"{LAB}/proof-rule", params={**params, "topic": topic}))
    assert proof["topics"][0]["state"] == "practising"
    after = payload(client.get(f"{LAB}/readiness", params=params))
    assert after["proven_share"] == 0.5


def test_admin_lab_proof_is_d017_and_count_alone_never_proves(client, isolated_student, monkeypatch):
    from experiments.prototype_1_3 import settings

    w, sid = isolated_student
    monkeypatch.setattr(w, "preset", "d017")
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d017"]))
    params = {"student_id": sid}
    rule = payload(client.get(f"{LAB}/proof-rule"))
    assert rule["rule"] == "D017"
    assert rule["shadow"] == {"fast_k": "not in this build"}
    repeated, distinct = [t for t, state in w.states(sid).items() if not state.assessments_taken][:2]
    with w.lock:
        for seq in range(1, rule["gates"]["checks_needed"] + 1):
            state = add_answer(w, sid, repeated, "t134-repeated-item", seq)
            add_answer(w, sid, distinct, f"t134-low-elo-{seq}", seq)
    assert state.assessments_taken >= rule["gates"]["checks_needed"]
    row, = payload(client.get(f"{LAB}/proof-rule", params={**params, "topic": repeated}))["topics"]
    assert row["progress"]["distinct_passes"] == 1
    assert row["state"] == "practising"
    row, = payload(client.get(f"{LAB}/proof-rule", params={**params, "topic": distinct}))["topics"]
    assert row["progress"]["distinct_passes"] >= rule["gates"]["distinct_passes_needed"]
    assert row["progress"]["ability"] < rule["gates"]["ability_needed"]
    assert row["state"] == "practising"


def test_admin_lab_first_plan_ready_requires_verified_plan(client, isolated_student):
    w, sid = isolated_student
    params = {"student_id": sid}
    ready = payload(client.get(f"{LAB}/first-week", params=params))
    assert ready["first_plan_ready"] is True
    assert ready["week"]["blocks"]
    assert ready["week"]["minutes"] <= ready["week"]["budget_minutes"]
    with w.lock:
        current = w.latest(sid)[1]
        invalid = {**current, "semesters": {**current["semesters"], "999": ["NOT-A-COURSE"]}}
        w.store.save_plan(sid, invalid, "T134_TEST", None, None)
    invalid_answer = payload(client.get(f"{LAB}/first-week", params=params))
    assert invalid_answer["first_plan_ready"] is False
    assert invalid_answer["week"] is None
    with w.lock:
        w.store.db.execute("DELETE FROM plan_versions WHERE student_id=?", (sid,))
        w.store.db.commit()
    missing = payload(client.get(f"{LAB}/first-week", params=params))
    assert missing["first_plan_ready"] is False
    assert missing["week"] is None


def test_admin_lab_bank_and_coverage_contract(client):
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("""SELECT m.skill, n.graph FROM kg_skill_material m
                       JOIN kg_questions q ON q.id=m.item
                       JOIN kg_nodes n ON n.id=m.skill AND n.kind='skill'
                       WHERE m.type='tests' AND q.needs_figure ORDER BY m.skill LIMIT 1""")
        sample = cur.fetchone()
    assert sample is not None
    params = {"graph": sample["graph"], "skill": sample["skill"]}
    bank = payload(client.get(f"{LAB}/bank", params={**params, "figures_only": True}))
    assert bank["items"]
    assert all(r["needs_figure"] and not r["servable"] for r in bank["items"])
    assert all(not ({"answer", "solution", "key"} & r.keys()) for r in bank["items"])
    trusted = payload(client.get(f"{LAB}/bank", params={**params, "trust": "proposed"}))
    assert all(r["trust"] == "proposed" and not r["servable"] for r in trusted["items"])
    all_rows = payload(client.get(f"{LAB}/bank", params=params))
    coverage = payload(client.get(f"{LAB}/bank/coverage", params=params))
    assert coverage["servable"] == sum(r["servable"] for r in all_rows["items"])
    assert coverage["r3"] == (coverage["servable"] >= 3)
    assert coverage["proves_skill_alone"] is False


def test_admin_lab_simulation_contract(client):
    from prototype.api.engine import world

    w = world()
    before = (w.clock(STUDENT), w.latest(STUDENT), w.store.events(STUDENT))
    payload(client.post(f"{LAB}/simulate", json={"student_id": STUDENT, "days": 2}), 422)
    started = payload(client.post(f"{LAB}/simulate", json={"student_id": STUDENT, "days": 1}))
    assert started["days"] == 1
    try:
        for _ in range(120):
            result = payload(client.get(f"{LAB}/simulate/{started['id']}"))
            if result["state"] not in {"queued", "running"}:
                break
            time.sleep(0.1)
        assert result["state"] == "done", result
        assert len(result["per_student"]) == 1
        assert result["per_student"][0]["series"]["answers"][0]["day"] == 1
        assert (w.clock(STUDENT), w.latest(STUDENT), w.store.events(STUDENT)) == before
    finally:
        client.delete(f"/api/admin/time/scenarios/{started['id']}")
