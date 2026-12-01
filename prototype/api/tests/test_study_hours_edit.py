"""Adobe case 1: a persisted study-hours-only edit at the engine and HTTP boundaries."""

import sqlite3
from contextlib import closing

from experiments.prototype_1 import verify
from experiments.prototype_1.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1.narrate import template
from experiments.prototype_1.schemas import PlanDelta, StudentProfile
from prototype.api import db, engine


def test_reducing_study_time_replans_only_the_week(monkeypatch, tmp_path):
    seed, students = mock_seed()
    student = next(student for student in students if student["student_id"] == "kabir")
    sid = student["student_id"]
    monkeypatch.setenv("P1_STUDENTS", sid)
    monkeypatch.setenv("P1_KG_FROM_PG", "0")
    monkeypatch.setenv("P1_PRESET", "d017")
    monkeypatch.setattr(engine.engine_settings, "ACTIVE", engine.engine_settings.ACTIVE.copy())
    monkeypatch.setattr(engine, "make_world", lambda: (KnowledgeGraph(seed), {}))
    raw_profile = {"semester": student["current_semester"], "courses_completed": student["completed_courses"]}
    monkeypatch.setattr(engine, "_read_profile", lambda *_: raw_profile)
    monkeypatch.setattr(engine.R, "profile_dict", lambda *_: student)
    monkeypatch.setattr(db, "reset_p1_tables", lambda: None)
    monkeypatch.setattr(engine.World, "set_clock", lambda *_: None)
    monkeypatch.setattr(engine.World, "clock", lambda *_: 0.0)

    def replay(path):
        monkeypatch.setenv("P1_DATA_DIR", str(path))
        w = engine.World()
        try:
            original = w.profile(sid)
            version, before = w.latest(sid)
            result = w.admin_set_profile(sid, {"weekly_hours_available": 2.0})
            assert result == {
                "before": {"weekly_hours_available": 4.0},
                "after": {"weekly_hours_available": 2.0},
                "replan": {"status": "replanned", "version": version + 1},
            }

            with closing(sqlite3.connect(w.path)) as persisted:
                row = persisted.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
                profile_json = row[0]
            profile = StudentProfile.model_validate_json(profile_json)
            assert profile == original.model_copy(update={"weekly_hours_available": 2.0})

            new_version, after = w.latest(sid)
            assert new_version == version + 1
            assert {key for key in before if before[key] != after[key]} == {"week"}
            old_week, week = before["week"], after["week"]
            assert week["minutes"] < old_week["minutes"]
            assert week["minutes"] <= week["budget_minutes"] == 120
            removed = {block["micro"] for block in old_week["blocks"]} - {block["micro"] for block in week["blocks"]}
            assert removed and removed <= set(week["deferred"])
            assert verify.verify_plan(after, profile, w.kg, w.states(sid), w.buddy.rules) == []
            assert w.buddy.llm is None

            history = w.store.plan_history(sid)[-1]
            assert history["trigger"] == "T7_ADMIN_EDIT"
            assert "weekly study time from 4 to 2 hours" in template(PlanDelta.model_validate(history["delta"]))
            return before, after, history
        finally:
            w.store.db.close()
            w._stack.close()

    assert replay(tmp_path / "first") == replay(tmp_path / "second")


def test_study_hours_only_admin_edit_is_visible_in_the_plan_and_change_card(client):
    sid = "S026"
    assert client.post("/api/admin/reset").status_code == 200
    w = engine.world()
    initial_version, before = w.latest(sid)
    old_hours = w.profile(sid).weekly_hours_available
    new_hours = old_hours / 2

    edit = client.patch(f"/api/admin/edit/student/{sid}", json={"weekly_hours_available": new_hours})
    assert edit.status_code == 200, edit.text
    audit = edit.json()["audit"]
    assert audit["before"] == {"weekly_hours_available": old_hours}
    assert audit["after"] == {"weekly_hours_available": new_hours}

    student = next(student for student in client.get("/api/students").json() if student["id"] == sid)
    assert student["weekly_hours"] == new_hours
    version, after = w.latest(sid)
    assert version == initial_version + 1
    assert {key for key in before if before[key] != after[key]} == {"week"}
    week = client.get(f"/api/students/{sid}/plan/week").json()
    assert week["budget_minutes"] == int(new_hours * 60)
    assert week["minutes"] == after["week"]["minutes"] < before["week"]["minutes"]
    assert week["minutes"] <= week["budget_minutes"]
    assert {block["micro"] for block in before["week"]["blocks"]} & set(week["deferred"])
    assert verify.verify_plan(after, w.profile(sid), w.kg, w.states(sid), w.buddy.rules) == []

    card = client.get(f"/api/students/{sid}/changes/{version}")
    assert card.status_code == 200, card.text
    reason = f"weekly study time from {old_hours:g} to {new_hours:g} hours"
    change = card.json()
    assert reason in change["reason"]
    assert reason in change["text"]
    assert change["why"] == "An admin edit prompted a plan refresh."
    assert "the catalogue changed" not in change["text"]
    assert "weekly_hours_available" not in change["text"]
