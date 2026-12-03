"""OUT-03/04: return checks grade an offered outside step without changing mastery."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from prototype.api import db, kg_read, retrieve
from prototype.api.engine import world


def _ok(response):
    assert response.status_code == 200, response.text
    return response.json()


def _attempt(token):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_outside_checks WHERE attempt_id = %s", (token,))
        return cur.fetchone()


def _answers(token, options):
    attempt = _attempt(token)
    key = kg_read.key_for(attempt["item_id"])[0]
    if key.format == "mcq":
        right = min(key.correct)
        return (right + 1) % len(options), right
    if key.format == "msq":
        return [], sorted(key.correct)
    return str(key.correct + max(2, abs(key.correct))), str(key.correct)


def _set_goal(client, sid, goal):
    return _ok(client.post(f"/api/students/{sid}/goal", json={"goal_id": goal}))


@pytest.mark.parametrize(("goal", "graph", "skill"), [
    ("GOAL_FOUNDER", "founder", "fnd_a_first_version_onboarding"),
    ("GOAL_DESIGNER", "design", "des_8pt_spacing_system"),
])
def test_return_check_is_scoped_persistent_and_graded_once(client, goal, graph, skill):
    _ok(client.post("/api/admin/reset"))
    sid, other = "S028", "S026"
    _set_goal(client, sid, goal)
    _set_goal(client, other, goal)
    base = f"/api/students/{sid}"
    route = f"{base}/outside/{skill}/check"
    offered = _ok(client.get(f"{base}/plan/week"))["outside"]
    assert skill in {step["skill"] for step in offered}
    another = next(step["skill"] for step in offered if step["skill"] != skill)
    profile_before = world().states(sid)
    evidence_before = world().store.events(sid)
    points_before = _ok(client.get(f"{base}/progress"))

    first = _ok(client.post(route))
    assert first["status"] == "question"
    question = first["question"]
    assert set(question) == {"format", "text", "options", "stem", "sources"}
    assert first == _ok(client.post(route))
    token = first["attempt_id"]
    assert client.post(f"/api/items/{token}/hint", json={"rung": 3}).status_code == 404
    item = _attempt(token)["item_id"]
    assert item not in str(first)
    assert item in {q["id"] for q in retrieve.questions_for(graph, skill, limit=200, with_sources=False)}
    assert _attempt(token)["correct"] is None

    wrong, right = _answers(token, question["options"])
    payload = {"attempt_id": token, "response": wrong}
    assert client.post(f"/api/students/{other}/outside/{skill}/check/answer", json=payload).status_code == 404
    assert client.post(f"{base}/outside/{another}/check/answer", json=payload).status_code == 404
    assert client.post(f"{route}/answer", json={"attempt_id": token, "response": {}}).status_code == 422
    if goal == "GOAL_FOUNDER":
        assert question["format"] == "numeric"
        for invalid in (f"{right} words", f"{right}; 123", "1e999", "NaN"):
            assert client.post(f"{route}/answer", json={**payload, "response": invalid}).status_code == 422
    assert _attempt(token)["correct"] is None

    miss = _ok(client.post(f"{route}/answer", json=payload))
    assert miss == {"attempt_id": token, "correct": False, "checked": False}
    assert _ok(client.post(f"{route}/answer", json={**payload, "response": right})) == miss
    step = next(s for s in _ok(client.get(f"{base}/today"))["outside"] if s["skill"] == skill)
    assert step["claimed"] and not step["checked"]

    fresh = _ok(client.post(route))
    assert fresh["status"] == "question" and fresh["attempt_id"] != token
    token2 = fresh["attempt_id"]
    assert _attempt(token2)["item_id"] != item
    _, right = _answers(token2, fresh["question"]["options"])
    payload = {"attempt_id": token2, "response": right}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _ok(client.post(f"{route}/answer", json=payload)), range(2)))
    assert results == [{"attempt_id": token2, "correct": True, "checked": True}] * 2
    assert _ok(client.post(route)) == {"status": "checked", "result": results[0]}
    step = next(s for s in _ok(client.get(f"{base}/today"))["outside"] if s["skill"] == skill)
    assert step["done"] and step["checked"]
    _ok(client.post(f"{base}/outside/{skill}", json={"done": False}))
    step = next(s for s in _ok(client.get(f"{base}/plan/week"))["outside"] if s["skill"] == skill)
    assert step["done"] and step["checked"] and not step["claimed"]
    assert world().store.events(sid) == evidence_before
    assert world().states(sid) == profile_before
    assert _ok(client.get(f"{base}/progress")) == points_before

    other_goal = "GOAL_DESIGNER" if goal == "GOAL_FOUNDER" else "GOAL_FOUNDER"
    _set_goal(client, sid, other_goal)
    assert client.post(route).status_code == 404
    assert client.post(f"{route}/answer", json=payload).status_code == 404


def test_uncovered_and_unoffered_steps_fail_closed(client, monkeypatch):
    _ok(client.post("/api/admin/reset"))
    base = "/api/students/S028"
    _set_goal(client, "S028", "GOAL_FOUNDER")
    skill = "fnd_a_first_version_iterating"
    questions_for = retrieve.questions_for

    def without_return_check(graph, topic, *args, **kwargs):
        if topic == skill and kwargs.get("return_check"):
            return []
        return questions_for(graph, topic, *args, **kwargs)

    monkeypatch.setattr(retrieve, "questions_for", without_return_check)
    outside = _ok(client.get(f"{base}/plan/week"))["outside"]
    offered_step = next(step for step in outside if step["skill"] == skill)
    assert not offered_step["check_available"]
    assert _ok(client.post(f"{base}/outside/{skill}/check")) == {"status": "unavailable"}
    step = next(s for s in _ok(client.get(f"{base}/today"))["outside"] if s["skill"] == skill)
    assert step["claimed"] and not step["checked"]
    skill = "fnd_burn_rate_and_runway"
    assert skill not in {step["skill"] for step in outside}  # same goal and real bank, no offered step
    assert client.post(f"{base}/outside/{skill}/check").status_code == 404
    assert client.post(f"{base}/outside/{skill}", json={"done": True}).status_code == 404


def test_pending_check_cannot_be_graded_after_question_becomes_ineligible(client):
    _ok(client.post("/api/admin/reset"))
    sid, skill = "S028", "des_8pt_spacing_system"
    _set_goal(client, sid, "GOAL_DESIGNER")
    route = f"/api/students/{sid}/outside/{skill}/check"
    issued = _ok(client.post(route))
    token = issued["attempt_id"]
    item_id = _attempt(token)["item_id"]
    _, right = _answers(token, issued["question"]["options"])

    with db.cursor() as cur:
        cur.execute("SELECT trust, needs_figure FROM kg_questions WHERE id = %s", (item_id,))
        old = cur.fetchone()
        assert old["trust"] in {"machine-checked", "person-checked", "calibrated"} and not old["needs_figure"]

    payload = {"attempt_id": token, "response": right}
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE kg_questions SET trust = 'proposed' WHERE id = %s", (item_id,))
        assert client.post(f"{route}/answer", json=payload).status_code == 409
        assert _attempt(token)["correct"] is None
        with db.cursor() as cur:
            cur.execute("UPDATE kg_questions SET trust = %s, needs_figure = true WHERE id = %s",
                        (old["trust"], item_id))
        assert client.post(f"{route}/answer", json=payload).status_code == 409
        replacement = _ok(client.post(route))["attempt_id"]
        assert _attempt(replacement)["item_id"] != item_id
        assert client.post(f"{route}/answer", json=payload).status_code == 404
    finally:
        with db.cursor() as cur:
            cur.execute("UPDATE kg_questions SET trust = %s, needs_figure = %s WHERE id = %s",
                        (old["trust"], old["needs_figure"], item_id))


def test_mechanical_software_priority_uses_active_bank(client):
    sid = "N01"
    base = f"/api/students/{sid}"
    _set_goal(client, sid, "GOAL_SDE")
    me_plan = _ok(client.get(f"{base}/plan/week"))
    assert retrieve.graphs_for(world().profile(sid)) == ["me", "cs"]
    coverage = _ok(client.get("/api/admin/coverage"))["mechanical_software"]
    assert coverage["ready_units"] == coverage["priority_units"] == 61, [
        row for row in coverage["skills"] if row["questions"] < 3
    ]
    assert sum(row["path"] == "outside" for row in coverage["skills"]) == 47
    offered = {step["skill"]: step for step in me_plan["outside"]}
    priority = {row["skill"] for row in coverage["skills"] if row["path"] == "outside"}
    skill = next(iter(sorted(offered.keys() & priority)))
    assert offered[skill]["check_available"]
    outside_week = f"{base}/outside/{skill}/check"
    before = world().store.events(sid)
    issued = _ok(client.post(outside_week))
    assert issued["status"] == "question"
    _, right = _answers(issued["attempt_id"], issued["question"]["options"])
    result = _ok(client.post(f"{outside_week}/answer", json={"attempt_id": issued["attempt_id"], "response": right}))
    assert result["checked"]
    refreshed = _ok(client.get(f"{base}/plan/week"))["outside"]
    assert next(step for step in refreshed if step["skill"] == skill)["checked"]
    assert world().store.events(sid) == before
    unoffered = next(iter(sorted(priority - offered.keys())))
    assert client.post(f"{base}/outside/{unoffered}/check").status_code == 404


def test_mechanical_ai_offers_and_grades_a_return_check(client):
    _ok(client.post("/api/admin/reset"))
    sid = "N01"
    base = f"/api/students/{sid}"
    learner = world()
    profile_before = learner.profile(sid)
    previous_registration = profile_before.registered_courses
    _set_goal(client, sid, "GOAL_AI")
    profile = learner.profile(sid)
    assert profile.programme == profile_before.programme
    assert profile.registered_courses == previous_registration
    assert retrieve.graphs_for(profile) == ["me", "cs"]

    steps = _ok(client.get(f"{base}/plan/week"))["outside"]
    skill = next(step["skill"] for step in steps if step["check_available"])
    route = f"{base}/outside/{skill}/check"
    before = learner.store.events(sid)
    issued = _ok(client.post(route))
    assert issued["status"] == "question"
    item = _attempt(issued["attempt_id"])["item_id"]
    assert item in {q["id"] for q in retrieve.questions_for("cs", skill, return_check=True, limit=200)}
    _, right = _answers(issued["attempt_id"], issued["question"]["options"])
    payload = {"attempt_id": issued["attempt_id"], "response": right}
    assert _ok(client.post(f"{route}/answer", json=payload))["checked"]
    step = next(s for s in _ok(client.get(f"{base}/today"))["outside"] if s["skill"] == skill)
    assert step["checked"] and step["check_available"]
    assert learner.store.events(sid) == before
    _set_goal(client, sid, "GOAL_DESIGNER")
    assert client.post(f"{route}/answer", json=payload).status_code == 404
