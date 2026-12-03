from prototype.api import mock_bank, quant_mock


def test_arena_sprint_is_timed_forward_only_and_scores_signed_points(client, monkeypatch):
    release = mock_bank.active_bank()
    sprint_items = release.form("goal_quant", 0)["sections"][0]["items"]
    url = "/api/students/S026/arena/mental-maths"
    clock = [1000.0]
    monkeypatch.setattr(quant_mock, "_now", lambda: clock[0])
    assert client.get(url).raise_for_status().json()["status"] == "ready"
    state = client.post(url).raise_for_status().json()
    assert state["remaining_s"] == 480
    assert state["sections"][0]["questions"] == 80
    assert state["sections"][0]["navigation"] == "forward_only"
    for index in range(3):
        assert state["step"] == index and len(state["question"]["options"]) == 4
        correct = min(release.supply.items[sprint_items[index]["id"]].key.correct)
        value = correct if index == 0 else (correct + 1) % 4 if index == 1 else None
        state = client.post(f"{url}/action", json={"type": "answer", "step": index, "response": value}).raise_for_status().json()
    assert client.post(f"{url}/action", json={"type": "answer", "step": 0, "response": None}).status_code == 409
    clock[0] += 480
    assert client.post(f"{url}/action", json={"type": "answer", "step": 3, "response": None}).status_code == 409
    done = client.get(url).raise_for_status().json()
    assert done["status"] == "complete"
    assert done["objective_scores"] == [{"name": "Mental Maths Sprint", "right": 1, "wrong": 1,
                                          "skipped": 78, "points": 0, "max_points": 80}]
