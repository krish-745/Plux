"""The shared reset restores both new learner attempts through their public routes."""


def test_reset_clears_quant_and_outside_attempts(client):
    sid = "S028"
    skill = "fnd_a_first_version_onboarding"
    student = f"/api/students/{sid}"
    quant = f"{student}/mock/quant/1"
    outside = f"{student}/outside/{skill}/check"

    client.post("/api/admin/reset").raise_for_status()
    client.post(f"{student}/goal", json={"goal_id": "GOAL_FOUNDER"}).raise_for_status()
    quant_attempt = client.post(quant).raise_for_status().json()
    assert quant_attempt["status"] == "question"
    first = client.post(outside).raise_for_status().json()
    assert first["status"] == "question"

    client.post("/api/admin/reset").raise_for_status()
    assert client.get(quant).raise_for_status().json()["status"] == "ready"
    client.post(f"{student}/goal", json={"goal_id": "GOAL_FOUNDER"}).raise_for_status()
    rejected = client.post(f"{outside}/answer", json={"attempt_id": first["attempt_id"], "response": 0})
    assert rejected.status_code == 404
    fresh = client.post(outside).raise_for_status().json()
    assert fresh["status"] == "question"
    assert fresh["attempt_id"] != first["attempt_id"]
