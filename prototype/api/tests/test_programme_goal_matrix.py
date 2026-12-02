"""Replay programme onboarding and all selectable goals on PostgreSQL."""

import pytest

from experiments.prototype_1 import verify
from prototype.api import programmes
from prototype.api.engine import world
from prototype.api.tests.test_onboarding import _finish, _start

PROGRAMMES = (
    ("B.Tech in Computer Science and Engineering", "programme", "CSX16", "CSX15"),
    ("B.Tech in Artificial Intelligence and Data Science", "programme", "CSX15", "CSX16"),
    ("B.Tech in Mechanical Engineering", "programme", None, "CSX16"),
    ("BS in Economics", "programme", "HSX40", "CSX16"),
    (programmes.CHEMICAL, "shared_btech", None, "CSX16"),
    (programmes.MTECH, "goal_only", None, "CSX16"),
)


@pytest.mark.parametrize("programme,scope,required,excluded", PROGRAMMES)
def test_onboarding_and_goal_switch_matrix(client, programme, scope, required, excluded, monkeypatch):
    monkeypatch.delenv("GATE_DRAFT_FORMS_DIR", raising=False)
    draft = _start(client, semester=4, programme=programme, claims={})
    assert client.post(f"/api/onboarding/{draft}/check/skip").status_code == 200
    sid = _finish(client, draft)["student_id"]
    base = f"/api/students/{sid}"
    w = world()
    profile = w.profile(sid)
    registration = profile.registered_courses
    courses = programmes.view(w.kg, programme).courses
    assert profile.programme == programme
    if required:
        assert required in courses
        assert required in registration
    assert excluded not in courses and excluded not in registration
    if scope == "shared_btech":
        assert "CSX02" in courses
        assert any(c.course_type == "Open_Elective" for c in courses.values())
    if scope == "goal_only":
        assert not courses

    goal_rows = {row["id"]: row for row in client.get("/api/goals").raise_for_status().json()}
    assert set(goal_rows) == {
        "GOAL_SDE", "GOAL_AI", "GOAL_DESIGNER", "GOAL_FOUNDER", "GOAL_CIVIL_SERVICES",
        "GOAL_HIGHER_STUDIES", "GOAL_FINANCE", "GOAL_GATE_CS", "GOAL_QUANT",
    }

    for goal, row in goal_rows.items():
        response = client.post(f"{base}/goal", json={"goal_id": goal})
        assert response.status_code == 200, (programme, goal, response.text)
        semester = client.get(f"{base}/plan/semester").raise_for_status().json()
        today = client.get(f"{base}/today").raise_for_status().json()
        assert semester["goal_id"] == goal and semester["goal_scope"] == row
        assert semester["coverage"]["programme_scope"] == scope
        assert today["coverage"]["goal_scope"] == row
        profile = w.profile(sid)
        assert profile.registered_courses == registration
        assert verify.verify_plan(w.latest(sid)[1], profile, w.kg, w.states(sid), w.buddy.rules) == []
        if goal in {"GOAL_DESIGNER", "GOAL_FOUNDER"}:
            assert today["outside"], (programme, goal)
        if goal == "GOAL_QUANT":
            assert row["mock"] == {"id": "quant", "available": True}
            assert len(client.get(f"{base}/mock/quant").raise_for_status().json()) == 3
        if goal == "GOAL_GATE_CS":
            assert row["mapped"] and row["mock"] == {"id": "gate", "available": False, "draft": True}
        if goal in {"GOAL_FINANCE", "GOAL_HIGHER_STUDIES", "GOAL_CIVIL_SERVICES"}:
            assert row["plan_mode"] == "guidance" and today["coverage"]["missing"]
            assert row["resources"] and all(link["url"].startswith("https://") for link in row["resources"])


@pytest.mark.parametrize("goal", ["GOAL_DESIGNER", "GOAL_FOUNDER", "GOAL_GATE_CS", "GOAL_QUANT"])
def test_mapped_goal_can_be_selected_directly_during_onboarding(client, goal, monkeypatch):
    monkeypatch.delenv("GATE_DRAFT_FORMS_DIR", raising=False)
    draft = _start(client, semester=4, programme=PROGRAMMES[1][0], goal=goal, claims={})
    assert client.get(f"/api/onboarding/{draft}").raise_for_status().json()["next_step"] == "check"
    assert client.post(f"/api/onboarding/{draft}/check/skip").status_code == 200
    assert client.get(f"/api/onboarding/{draft}").raise_for_status().json()["next_step"] == "time"
    out = _finish(client, draft)
    sid = out["student_id"]
    assert out["reveal"]["goal_id"] == goal
    assert out["reveal"]["wanted_goal"] is None
    assert world().profile(sid).goal_id == goal
