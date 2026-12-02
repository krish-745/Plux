"""R-024 over HTTP: the route reads the student's answers and the goal's weights. Throwaway database only."""

from __future__ import annotations

from prototype.api.engine2 import events_v2


def test_levels_route_lists_units_with_what_the_goal_asks(client):
    client.post("/api/admin/reset")
    events_v2.clear("S026")
    client.post("/api/students/S026/goal", json={"goal_id": "GOAL_SDE"})
    r = client.get("/api/admin/engine2/S026/levels")
    assert r.status_code == 200
    body = r.json()
    assert body["units"] and "advanced rule" in body["untested"]
    top = [u for u in body["units"] if u["goal_asks"]["level"] == "advanced"]
    assert top, "an SDE card with weight 1.0 asks for Advanced"
    assert all(u["goal_asks"]["line"] == "Goal asks for Advanced" for u in top)
    assert all(u["level"] in {"none", "beginner", "intermediate", "advanced"} for u in body["units"])


def test_two_answers_right_show_beginner_only_when_both_are_passes(client):
    client.post("/api/admin/reset")
    events_v2.clear("S026")
    wk = client.get("/api/students/S026/plan/week").json()
    topic = wk["blocks"][0]["topic"]
    b = client.get(f"/api/students/S026/blocks/{topic}").json()
    qs = [q for q in b["questions"] if q["gradable"]][:2]
    r = client.post(f"/api/students/S026/blocks/{topic}/answers", json={"answers": [
        {"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0], "seconds": 20} for q in qs]}).json()
    rights = sum(1 for x in r["results"] if x["correct"])
    unit = next(u for u in client.get("/api/admin/engine2/S026/levels").json()["units"] if u["topic"] == topic)
    if rights == 2:
        assert unit["level"] in {"beginner", "intermediate", "advanced"}
    else:
        assert unit["level"] in {"none", "intermediate"}


def test_unknown_student_is_404(client):
    assert client.get("/api/admin/engine2/NOPE/levels").status_code == 404
    assert client.get("/api/admin/engine2/NOPE/evidence").status_code == 404
