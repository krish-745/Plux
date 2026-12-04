"""STU-04/M8 reviewer evidence and the live level projection."""

from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.engine2.levels import Bank, Pass, compute


def test_outside_step_preserves_checked_proof_and_advanced_requirements():
    bank = Bank(easy=2, hard=2)
    easy = [Pass("easy1", "easy"), Pass("easy2", "easy")]
    hard = [Pass("hard1", "hard", "timed"), Pass("hard2", "hard")]
    assert compute([], False, bank, outside_confirmed=True)["level"] == "beginner"
    credited = compute(easy, False, bank, 1, outside_confirmed=True)
    assert credited["level"] == "intermediate"
    assert credited["checked_level"] == "beginner"
    assert credited["levels"]["intermediate"]["status"] == "not_yet"
    assert credited["offer"]["band"] == "medium"
    assert compute(hard, False, bank, outside_confirmed=True)["level"] == "intermediate"
    assert compute(easy, True, bank, outside_confirmed=True)["level"] == "intermediate"
    assert compute(hard, True, bank, outside_confirmed=True)["level"] == "advanced"


def test_viva_requires_reviewer_and_is_gated(monkeypatch):
    from prototype.api.main import app

    client = TestClient(app)
    path = "/api/admin/students/unknown/outside-work"
    monkeypatch.setenv("FUNDA_OUTSIDE_WORK", "0")
    assert client.post(path, json={}).status_code == 404
    assert path.replace("unknown", "{sid}") not in client.get("/openapi.json").json()["paths"]


def test_viva_persists_once_per_skill_and_forget_and_reset_remove_it(client, monkeypatch):
    from prototype.api import engine
    from prototype.api.outside_work import router

    monkeypatch.setenv("FUNDA_OUTSIDE_WORK", "1")
    monkeypatch.setenv("FUNDA_OUTSIDE_WORK_REVIEW_TOKEN", "test-reviewer")
    review_app = FastAPI()
    review_app.include_router(router)
    reviewer = TestClient(review_app)
    sid = "S026"
    client.post("/api/admin/reset").raise_for_status()
    w = engine.world()
    skills = list(w.kg.goals[w.profile(sid).goal_id].targets)[:3]
    assert len(skills) == 3
    before = w.store.states(sid)
    before_events = w.store.events(sid)
    level_path = f"/api/admin/engine2/{sid}/levels"
    before_levels = client.get(level_path).raise_for_status().json()
    review_path = f"/api/admin/students/{sid}/outside-work"
    headers = {"Authorization": "Bearer test-reviewer"}
    first, second, failed = str(uuid4()), str(uuid4()), str(uuid4())

    def record(result, ref, skill_ids, **extra):
        return reviewer.post(review_path, headers=headers, json={
            "kind": "outside_viva", "result": result, "artefact_ref": ref, "skill_ids": skill_ids, **extra,
        })

    assert reviewer.post(review_path, json={
        "result": "confirmed", "artefact_ref": first, "skill_ids": skills,
    }).status_code == 401
    assert reviewer.post(review_path, headers={"Authorization": "Bearer incorrect"}, json={
        "result": "confirmed", "artefact_ref": first, "skill_ids": skills,
    }).status_code == 401
    assert record("confirmed", first, [skills[0], "missing-skill"]).status_code == 422
    assert record("confirmed", first, skills, marks=100).status_code == 422
    negative = record("not_yet", failed, skills).raise_for_status().json()
    assert negative["result"] == "not_yet"
    assert client.get(level_path).raise_for_status().json() == before_levels
    evidence = record("confirmed", first, skills).raise_for_status().json()
    assert datetime.fromisoformat(evidence["recorded_at"]).tzinfo is not None
    assert record("confirmed", first, skills[::-1]).raise_for_status().json() == evidence
    evidence_path = f"/api/admin/engine2/{sid}/evidence"
    assert client.get(evidence_path).raise_for_status().json()["outside_work"] == [negative, evidence]

    def levels():
        return {unit["topic"]: unit for unit in client.get(level_path).raise_for_status().json()["units"]}

    promoted = levels()
    for skill in skills:
        assert promoted[skill]["level"] == "beginner"
        assert promoted[skill]["checked_level"] == "none"
    assert all(unit["level"] != "advanced" for unit in promoted.values())
    record("not_yet", first, skills).raise_for_status()
    record("confirmed", second, [skills[0]]).raise_for_status()
    reviewer.delete(f"/api/admin/students/S028/outside-work/{first}", headers=headers).raise_for_status()
    assert levels() == promoted
    assert w.store.states(sid) == before
    assert w.store.events(sid) == before_events

    reviewer.delete(f"{review_path}/{first}", headers=headers).raise_for_status()
    assert first not in {row["artefact_ref"] for row in
                         client.get(evidence_path).raise_for_status().json()["outside_work"]}
    remaining = levels()
    assert remaining[skills[0]]["level"] == "beginner"
    assert all(remaining[skill]["level"] == "none" for skill in skills[1:])
    reviewer.delete(f"{review_path}/{second}", headers=headers).raise_for_status()
    assert client.get(level_path).raise_for_status().json() == before_levels

    record("confirmed", first, skills).raise_for_status()
    client.post("/api/admin/reset").raise_for_status()
    assert client.get(level_path).raise_for_status().json() == before_levels
    assert client.get(evidence_path).raise_for_status().json()["outside_work"] == []
