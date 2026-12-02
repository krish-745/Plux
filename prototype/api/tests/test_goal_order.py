"""T165 and T139 over the live routes and Postgres engine store."""

import pytest

from prototype.api import planlog
from prototype.api.engine import world


SID = "S028"
BASE = f"/api/students/{SID}"
SDE = "GOAL_SDE"
AI = "GOAL_AI"
GATE = "GOAL_GATE_CS"


def test_goal_order_neighbourhood_and_horizon(client):
    w = world()
    profile = w.profile(SID)
    try:
        assert profile.goal_id == SDE
        w.store.update_profile(profile.model_copy(update={"goal_ids": [AI]}))
        response = client.get(f"{BASE}/goals/order")
        assert response.status_code == 200
        assert response.json() == {"goals": [
            {"goal_id": SDE, "name": "Software engineer", "primary": True},
            {"goal_id": AI, "name": "AI engineer", "primary": False},
        ]}

        response = client.get(f"{BASE}/goals/{SDE}/neighbourhood")
        assert response.status_code == 200
        body = response.json()
        assert body.keys() == {"goal_id", "neighbours"}
        assert body["goal_id"] == SDE
        neighbours = body["neighbours"]
        assert len(neighbours) == len(w.kg.goals) - 1
        assert neighbours == sorted(neighbours, key=lambda row: (-row["score"], row["goal_id"]))
        by_id = {row["goal_id"]: row for row in neighbours}
        assert SDE not in by_id
        goal, neighbour = w.kg.goals[SDE], w.kg.goals[AI]
        shared_courses = sorted(set(goal.courses) & set(neighbour.courses))
        shared_topics = sorted(set(goal.targets) & set(neighbour.targets))
        assert by_id[AI] == {
            "goal_id": AI,
            "name": "AI engineer",
            "shared_courses": shared_courses,
            "shared_topics": shared_topics,
            "score": len(shared_courses) + len(shared_topics),
            "counts_for": 2,
        }

        response = client.get(f"{BASE}/goals/next-horizon")
        assert response.status_code == 200
        assert response.json() == {"offer": None}
        w.store.update_profile(w.profile(SID).model_copy(update={"current_semester": profile.last_semester}))
        response = client.get(f"{BASE}/goals/next-horizon")
        assert response.status_code == 200
        assert response.json() == {"offer": {
            "goal_id": AI, "name": "AI engineer", "reason": "last_semester", "source": "ordered",
        }}
    finally:
        w.store.update_profile(profile)


def test_goal_order_keeps_secondary_edits_and_puts_back_the_previous_list(client):
    w = world()
    old_version = w.latest(SID)[0]
    original = [SDE, GATE]
    response = client.put(f"{BASE}/goals/order", json={"goal_ids": original})
    assert response.status_code == 200
    assert w.profile(SID).goal_ids == original
    assert w.latest(SID)[0] == old_version

    requested = [AI, SDE]
    response = client.put(f"{BASE}/goals/order", json={"goal_ids": requested})
    assert response.status_code == 200, response.text
    body = response.json()
    version = w.latest(SID)[0]
    assert version > old_version
    assert body["undo"] == {"version": version}
    assert w.profile(SID).goal_id == w.latest(SID)[1]["goal_id"] == AI
    assert w.profile(SID).goal_ids == requested
    entry = planlog.meta(SID)[version]
    assert entry["kind"] == "change_goal"
    assert entry["inputs_before"]["goal_ids"] == original
    assert entry["inputs_after"]["goal_ids"] == requested

    response = client.post(f"{BASE}/plan-log/{version}/put-back")
    assert response.status_code == 200, response.text
    body = response.json()
    if body["status"] == "proposed":
        body = client.post(f"{BASE}/proposals/{body['id']}/approve").json()
    assert body["status"] == "applied", body
    assert w.profile(SID).goal_id == w.latest(SID)[1]["goal_id"] == SDE
    assert w.profile(SID).goal_ids == original


def test_interests_only_reorder_the_week(client, monkeypatch):
    from experiments.prototype_1_3 import micro

    w = world()
    old_version, old_plan = w.latest(SID)
    old_blocks = old_plan["week"]["blocks"]
    states = {k: s.model_dump() for k, s in w.store.states(SID).items()}
    evidence = w.store.events(SID)
    topic = next(
        block["micro"] for block in old_blocks
        if micro.apply_interest(old_blocks, w.kg, [block["micro"]])[1]["moved_earlier"]
    )

    def unexpected_schedule(*_args, **_kwargs):
        pytest.fail("an interests edit must reuse the saved week even if scheduling inputs have changed")

    monkeypatch.setattr(micro, "build_week", unexpected_schedule)
    response = client.put(f"{BASE}/interests", json={"micro_ids": [topic]})
    assert response.status_code == 200, response.text
    version, new_plan = w.latest(SID)
    assert version > old_version
    assert w.profile(SID).interests == [topic]
    new_week = new_plan["week"]
    assert new_week["interest"]["declared"] == [topic]
    assert new_week["interest"]["moved_earlier"] == [topic]
    new_blocks = new_week["blocks"]
    assert new_blocks != old_blocks
    assert {b["micro"]: b for b in new_blocks} == {b["micro"]: b for b in old_blocks}
    assert {k: v for k, v in new_week.items() if k not in ("blocks", "interest")} == {
        k: v for k, v in old_plan["week"].items() if k not in ("blocks", "interest")
    }
    assert {k: v for k, v in new_plan.items() if k != "week"} == {k: v for k, v in old_plan.items() if k != "week"}
    assert {k: s.model_dump() for k, s in w.store.states(SID).items()} == states
    assert w.store.events(SID) == evidence
    visible = client.get(f"{BASE}/plan/week")
    assert visible.status_code == 200
    assert [b["topic"] for b in visible.json()["blocks"]] == [b["micro"] for b in new_blocks]

    repeated = client.put(f"{BASE}/interests", json={"micro_ids": [topic]})
    assert repeated.status_code == 200
    assert w.latest(SID)[0] == version

    cleared = client.put(f"{BASE}/interests", json={"micro_ids": []})
    assert cleared.status_code == 200
    assert w.profile(SID).interests == []
    assert w.latest(SID)[1]["week"]["blocks"] == old_blocks


@pytest.mark.parametrize(("path", "payload"), [
    ("goals/order", {"goal_ids": [AI, "GOAL_UNKNOWN"]}),
    ("goals/order", {"goal_ids": []}),
    ("interests", {"micro_ids": ["micro_unknown"]}),
])
def test_invalid_profile_edits_return_blocked_without_changes(client, path, payload):
    w = world()
    profile, plan, log = w.profile(SID), w.latest(SID), planlog.meta(SID)
    response = client.put(f"{BASE}/{path}", json=payload)
    assert response.status_code == 409, response.text
    body = response.json()
    assert body.keys() == {"error", "detail"}
    assert body["error"] == "blocked"
    assert body["detail"].keys() == {"blocked_by", "rule_text", "nearest"}
    assert all(body["detail"].values())
    assert (w.profile(SID), w.latest(SID), planlog.meta(SID)) == (profile, plan, log)


def test_rejected_replan_restores_primary_and_order(client, monkeypatch):
    from experiments.prototype_1_3.orchestrator import PlanInvalid

    w = world()
    profile, plan, log = w.profile(SID), w.latest(SID), planlog.meta(SID)

    def reject(*_args, **_kwargs):
        raise PlanInvalid("the proposed plan broke a rule")

    monkeypatch.setattr(w.buddy, "_replan_macro", reject)
    target = AI if profile.goal_id != AI else SDE
    response = client.put(f"{BASE}/goals/order", json={"goal_ids": [target]})
    assert response.status_code == 409, response.text
    assert response.json()["error"] == "blocked"
    assert (w.profile(SID), w.latest(SID), planlog.meta(SID)) == (profile, plan, log)
