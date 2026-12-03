import pytest

from prototype.api.retrieve import ENGINE_GOALS

SID = "S026"
BASE = f"/api/students/{SID}/mock/goals"


@pytest.mark.parametrize("goal", sorted(ENGINE_GOALS))
def test_availability_uses_the_active_release_form(client, goal):
    from bank.mocks.build import build_form
    from prototype.api.mock_bank import active_bank

    release = active_bank()
    expected = build_form(ENGINE_GOALS[goal], 0, release.supply)
    reply = client.get(f"{BASE}/{goal}")
    assert reply.status_code == 200
    form = reply.json()["forms"][0]
    assert form["status"] == expected["status"]
    assert form["bank_sha"] == release.supply.bank_sha
    assert form["short_slots"] == expected["short_slots"]
    assert all("items" not in section for section in form["sections"])
    for section in expected["sections"]:
        for item in section["items"]:
            assert release.supply.items[item["id"]].key.gradable
    if expected["status"] != "full":
        assert client.post(f"{BASE}/{goal}/attempt").status_code == 409


def test_mock_uses_postgres_clock_and_server_grading(client, monkeypatch):
    from bank.mocks.build import build_form, grade_form
    from prototype.api import goal_mocks
    from prototype.api.engine import world
    from prototype.api.mock_bank import active_bank

    release = active_bank()
    goal = "GOAL_FOUNDER"
    seed_goal = ENGINE_GOALS[goal]
    expected = build_form(seed_goal, 0, release.supply)
    assert expected["status"] == "full"
    url = f"{BASE}/{goal}/attempt"
    clock = [1000.0]
    monkeypatch.setattr(goal_mocks, "_now", lambda: clock[0])
    checks = len(world().store.events(SID))
    started = client.post(url).json()
    assert started["status"] == "in_progress", started
    assert started["deadline_at"] == 1000.0 + expected["time_limit_s"]
    assert client.post(url).json()["attempt_id"] == started["attempt_id"]
    question = started["questions"][0]
    qid = question["id"]
    assert "key" not in question and "answer" not in question
    key = release.supply.items[qid].key.correct
    response = min(key) if question["format"] == "mcq" else str(key)
    token = {"attempt_id": started["attempt_id"]}
    assert client.put(f"{url}/answers/not-in-form", json={**token, "response": response}).status_code == 422
    assert client.put(f"{url}/answers/{qid}", json={**token, "response": response}).status_code == 200
    clock[0] = started["deadline_at"] + 1
    assert client.put(f"{url}/answers/{qid}", json={**token, "response": None}).status_code == 409
    complete = client.post(f"{url}/submit", json=token).json()
    assert complete["reason"] == "time_limit"
    assert complete["result"] == grade_form(seed_goal, 0, release.supply, {qid: response})
    assert len(world().store.events(SID)) == checks


def test_levels_view_matches_active_goal_receipts(client):
    from bank.mocks.bands import band_receipts
    from prototype.api.engine import world
    from prototype.api.mock_bank import active_bank

    release = active_bank()
    goal_id = world().profile(SID).goal_id
    receipts = band_receipts(release.supply)["goals"].get(ENGINE_GOALS.get(goal_id), {}).get("units", {})
    reply = client.get(f"/api/admin/engine2/{SID}/levels").raise_for_status().json()
    assert reply["bank_release"] == release.version
    assert reply["units"]
    for unit in reply["units"]:
        expected = receipts.get(unit["topic"])
        assert unit["level_allowed"] is bool(expected and expected["level_allowed"])
        if expected is None or not any(expected["levels_allowed"].values()):
            assert unit["level"] == "none"
            assert unit["label"] == "not enough questions yet"


def test_mock_attempt_cannot_resume_under_a_different_policy(client, monkeypatch):
    from prototype.api import mock_bank

    url = "/api/students/S028/mock/goals/GOAL_FOUNDER/attempt"
    started = client.post(url)
    assert started.status_code == 200
    monkeypatch.setattr(mock_bank, "_policy_digest", lambda: "changed policy")
    assert client.get(url).status_code == 409
    assert client.post(url).status_code == 409


def test_unknown_active_release_never_falls_back_to_an_older_form(client):
    from prototype.api import db, mock_bank

    version = mock_bank.active_bank().version + 100
    with db.cursor() as cur:
        cur.execute("INSERT INTO bank_releases (version, sha) VALUES (%s, 'other-release')", (version,))
    try:
        assert client.get(f"{BASE}/GOAL_FOUNDER").status_code == 503
        assert client.get(f"/api/admin/engine2/{SID}/levels").status_code == 503
    finally:
        with db.cursor() as cur:
            cur.execute("DELETE FROM bank_releases WHERE version = %s", (version,))


def test_goal_without_seed_blueprint_returns_not_published(client):
    response = client.get(f"{BASE}/GOAL_CIVIL_SERVICES")
    assert response.status_code == 404
    assert response.json()["detail"]["status"] == "not_published"
