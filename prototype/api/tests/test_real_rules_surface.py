"""The semester route and the Plux lookup carry the live plan's rule states."""

from contextlib import closing, nullcontext
from types import SimpleNamespace

from fastapi.testclient import TestClient

from experiments.prototype_1_3.tests.test_real_rules import ME, world
from prototype.api import admin_edit, explain, main, tools, views


def test_semester_route_and_plux_lookup_return_rule_states(monkeypatch):
    buddy, profile = world(programme=ME)
    sid = profile.student_id
    with closing(buddy.store.db):
        buddy.initial_plan(sid)
        latest = buddy.store.latest_plan(sid)
        stored = latest[1]["academic_rules"]
        p = buddy.store.profile(sid)
        w = SimpleNamespace(buddy=buddy, kg=buddy.kg, latest=lambda _: latest, profile=lambda _: p, student_ids=[sid])
        monkeypatch.setattr(admin_edit, "sync_pending", lambda: None)
        monkeypatch.setattr(admin_edit, "sync_record_edits", lambda *_: None)
        monkeypatch.setattr(main, "world", lambda: w)
        monkeypatch.setattr(explain, "world", lambda: w)
        monkeypatch.setattr(views.kg_read, "course_names", dict)
        monkeypatch.setattr(tools.db, "cursor", lambda: nullcontext(SimpleNamespace(execute=lambda *_: None)))
        with closing(TestClient(main.app)) as client:
            response = client.get(f"/api/students/{sid}/plan/semester")
        assert response.status_code == 200, response.text
        assert response.json().get("academic_rules") == stored
        result = tools.run(tools.Ctx(w=w, sid=sid), "look_up", {"what": "plan_semester"})
        assert result.get("academic_rules") == stored
        assert {r["state"] for r in stored["rules"]} >= {"verified", "unverified"}

        stored["unresolved"].update({f"FAKE{i}": "Source is not published." for i in range(400)})
        limited = tools.run(tools.Ctx(w=w, sid=sid), "look_up", {"what": "plan_semester"})["academic_rules"]
        assert limited["unresolved_count"] == len(stored["unresolved"])
        assert {(r["kind"], r["state"]) for r in limited["rules"]} == {
            (r["kind"], r["state"]) for r in stored["rules"]
        }
