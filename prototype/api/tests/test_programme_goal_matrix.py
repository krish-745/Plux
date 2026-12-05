"""Replay programme onboarding and all selectable goals on PostgreSQL."""

import pytest

from experiments.prototype_1_3 import verify
from prototype.api import onboarding, programmes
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
        if goal in {"GOAL_FINANCE", "GOAL_HIGHER_STUDIES"}:  # GOAL_CIVIL_SERVICES has a published map now (kg/upsc)
            assert row["plan_mode"] == "guidance" and today["coverage"]["missing"]
            assert row["resources"] and all(link["url"].startswith("https://") for link in row["resources"])


def test_switch_to_goal_with_unpublished_map_returns_catalogue_plan(client):
    draft = _start(client, semester=4, programme=PROGRAMMES[0][0], claims={})
    assert client.post(f"/api/onboarding/{draft}/check/skip").status_code == 200
    sid = _finish(client, draft)["student_id"]
    path = f"/api/students/{sid}"
    w = world()
    goal = "GOAL_HIGHER_STUDIES"
    assert w.profile(sid).goal_id != goal
    assert not w.kg.goals[goal].targets
    note = {"type": "not_published", "rule": "goal_planning_map",
            "rule_text": "The planning rules for this goal are not published."}

    response = client.post(f"{path}/goal", json={"goal_id": goal})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["notes"] == [note]
    assert body["plan"]["goal_id"] == goal
    assert body["plan"]["notes"] == [note]
    semester = client.get(f"{path}/plan/semester").raise_for_status().json()
    assert semester["goal_id"] == goal and semester["notes"] == [note]
    assert any(term["courses"] for term in semester["semesters"])
    profile = w.profile(sid)
    assert profile.goal_id == goal
    assert verify.verify_plan(w.latest(sid)[1], profile, w.kg, w.states(sid), w.buddy.rules) == []


@pytest.mark.parametrize("goal", ["GOAL_DESIGNER", "GOAL_FOUNDER", "GOAL_GATE_CS", "GOAL_QUANT"])
@pytest.mark.parametrize("legacy", [False, True])
def test_mapped_goal_can_be_selected_directly_during_onboarding(client, goal, legacy, monkeypatch):
    monkeypatch.delenv("GATE_DRAFT_FORMS_DIR", raising=False)
    draft = _start(client, semester=4, programme=PROGRAMMES[1][0], goal=goal, claims={})
    if legacy:
        facts = onboarding._load(draft)["facts"]
        facts["goals"]["value"]["lead_mapped"] = False
        onboarding._save(draft, facts=facts)
    restored = client.get(f"/api/onboarding/{draft}").raise_for_status().json()
    assert restored["facts"]["goals"]["value"]["lead_mapped"]
    assert restored["next_step"] == "check"
    assert client.post(f"/api/onboarding/{draft}/check/skip").status_code == 200
    assert client.get(f"/api/onboarding/{draft}").raise_for_status().json()["next_step"] == "time"
    out = _finish(client, draft)
    sid = out["student_id"]
    assert out["reveal"]["goal_id"] == goal
    assert out["reveal"]["wanted_goal"] is None
    assert world().profile(sid).goal_id == goal


def test_programme_change_invalidates_ineligible_claims(client):
    cse, economics = PROGRAMMES[0][0], PROGRAMMES[3][0]
    w = world()
    cse_subjects = client.get("/api/onboarding/options", params={
        "programme": cse, "goal_id": "GOAL_SDE",
    }).raise_for_status().json()["subjects"]
    economics_courses = programmes.view(w.kg, economics).courses
    claim = next(row["code"] for row in cse_subjects if row["code"] not in economics_courses)
    draft = _start(client, semester=4, claims={claim: "comfortable"})
    route = f"/api/onboarding/{draft}"
    assert client.post(f"{route}/check/skip").status_code == 200
    changed = client.patch(route, json={
        "step": "background", "value": {"programme": economics, "semester": 4},
    }).raise_for_status().json()
    assert changed["next_step"] == "claims"
    restored = client.get(route).raise_for_status().json()
    assert "claims" not in restored["facts"]
    assert not restored["check"]["started"]

    # A draft edited before the fix can already have stale saved claims.
    facts = restored["facts"]
    facts["claims"] = {"value": {"levels": {claim: "comfortable"}}, "source": "you_said"}
    onboarding._save(draft, facts=facts)
    assert client.post(f"{route}/check/skip").status_code == 200
    out = _finish(client, draft)
    assert out["reveal"]["said"] == []
    assert world().profile(out["student_id"]).self_declared_skills == {}
    fit = client.get(f"/api/engine2/{out['student_id']}/fit-band").raise_for_status().json()
    assert fit["programme_on_file"]
    semester = client.get(f"/api/students/{out['student_id']}/plan/semester").raise_for_status().json()
    assert semester["coverage"]["programme_note"] == programmes.ECONOMICS_NOTE
    assert programmes.ECONOMICS_NOTE in fit["words"]
