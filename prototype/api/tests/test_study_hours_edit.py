"""Adobe case 1: a persisted study-hours-only edit at the engine and HTTP boundaries."""

import json

from evals.adobe import receipt
from experiments.prototype_1_3 import verify
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.narrate import template
from experiments.prototype_1_3.schemas import PlanDelta, StudentProfile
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
            w.reset()  # the engine store is Postgres and outlives the world: start each replay from the seed (was a fresh sqlite file)
            original = w.profile(sid)
            version, before = w.latest(sid)
            result = w.admin_set_profile(sid, {"weekly_hours_available": 2.0})
            assert result == {
                "before": {"weekly_hours_available": 4.0},
                "after": {"weekly_hours_available": 2.0},
                "replan": {"status": "replanned", "version": version + 1},
            }

            row = w.store.db.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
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


def test_study_hours_only_admin_edit_is_visible_in_the_plan_and_change_card(client, record_property):
    sid = "S026"

    def persisted(w):
        conn = w.store.db  # the engine store is Postgres behind pgshim (6.4), which takes these queries as written
        (profile,) = conn.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
        ledger = conn.execute(
            "SELECT payload_json FROM evidence_log WHERE student_id=? ORDER BY event_id", (sid,),
        ).fetchall()
        states = conn.execute(
            "SELECT state_json FROM student_skill_state WHERE student_id=? ORDER BY skill_id", (sid,),
        ).fetchall()
        version, plan = conn.execute(
            "SELECT version, plan_json FROM plan_versions WHERE student_id=? ORDER BY version DESC LIMIT 1", (sid,),
        ).fetchone()
        # the store merges the academic record into the profile (bf570be6); the raw column holds the rest
        return w.store.profile(sid), ledger, states, version, json.loads(plan)

    def replay():
        assert client.post("/api/admin/reset").status_code == 200
        w = engine.world()
        before = persisted(w)
        profile, ledger, states, initial_version, initial_plan = before
        old_hours = profile.weekly_hours_available
        new_hours = old_hours / 2

        edit = client.patch(f"/api/admin/edit/student/{sid}", json={"weekly_hours_available": new_hours})
        assert edit.status_code == 200, edit.text
        audit = edit.json()["audit"]
        assert audit["before"] == {"weekly_hours_available": old_hours}
        assert audit["after"] == {"weekly_hours_available": new_hours}

        student = next(student for student in client.get("/api/students").json() if student["id"] == sid)
        assert student["weekly_hours"] == new_hours
        result = persisted(w)
        new_profile, new_ledger, new_states, version, after = result
        assert new_profile == profile.model_copy(update={"weekly_hours_available": new_hours})
        assert (new_ledger, new_states) == (ledger, states)
        assert version == initial_version + 1
        assert {key for key in initial_plan if initial_plan[key] != after[key]} == {"week"}
        week = client.get(f"/api/students/{sid}/plan/week").raise_for_status().json()
        assert week["budget_minutes"] == int(new_hours * 60)
        # the week screen goes through the calendar (exam/fest weeks trim blocks), so it can show fewer minutes
        # than the saved plan; the saved plan must shrink and the screen must not show more than it
        assert after["week"]["minutes"] < initial_plan["week"]["minutes"]
        assert week["minutes"] <= after["week"]["minutes"]
        assert week["minutes"] <= week["budget_minutes"]
        old_topics = {block["micro"] for block in initial_plan["week"]["blocks"]}
        removed = sorted(old_topics - {block["micro"] for block in after["week"]["blocks"]})
        assert removed and set(removed) <= set(week["deferred"])
        violations = verify.verify_plan(after, new_profile, w.kg, w.states(sid), w.buddy.rules)
        assert violations == [] and w.buddy.llm is None

        change = client.get(f"/api/students/{sid}/changes/{version}").raise_for_status().json()
        reason = f"weekly study time from {old_hours:g} to {new_hours:g} hours"
        assert reason in change["reason"]
        assert reason in change["text"]
        assert change["why"] == "An admin edit prompted a plan refresh."
        costs = {
            block["micro"]: sum(item["minutes"] for item in block["items"])
            for block in initial_plan["week"]["blocks"] if block["micro"] in removed
        }
        saved_delta = w.store.plan_history(sid)[-1]["delta"]
        assert change["deferred_study"] == saved_delta["deferred_study"]
        assert {row["micro"]: row["minutes"] for row in change["deferred_study"]} == costs
        assert all(f"({minutes:g} min)" in change["text"] for minutes in costs.values())
        assert "the catalogue changed" not in change["text"]
        assert "weekly_hours_available" not in change["text"]
        return receipt(
            before, result, change["reason"], verifier_violations=violations,
            planned_minutes=[initial_plan["week"]["minutes"], week["minutes"]], deferred=removed,
            deferred_study=change["deferred_study"],
        )

    first = replay()
    assert first == replay()
    record_property("adobe_1", first)
