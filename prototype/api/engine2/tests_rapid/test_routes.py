"""R-020 and R-022 through the routes, on dev students (evals/students/profiles, never .heldout).
Needs Postgres (a throwaway database, P1_TEST_DB); skipped when it is not up."""

from __future__ import annotations

from prototype.api import db
from prototype.api.engine import world

DEV = "S028"  # a dev student: CSE, software engineer


def _reset_rapid(sid: str) -> None:
    from prototype.api.engine2 import loop_router

    loop_router._table()
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_rapid_fire WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_rapid_fire_done WHERE student_id=%s", (sid,))


def _drive(client, sid: str, right_every: int = 0) -> tuple[list[str], dict]:
    """Answer the whole check: Don't know on all, or (right_every) a typed guess on every n-th. Returns the question ids."""
    ids, last = [], {}
    for _ in range(12):
        n = client.post(f"/api/engine2/{sid}/rapid-fire/next").json()
        if n["done"]:
            return ids, n
        q = n["question"]["item_id"]
        ids.append(q)
        dk = not (right_every and len(ids) % right_every == 0)
        r = client.post(f"/api/engine2/{sid}/rapid-fire/answer",
                        json={"item_id": q, "dont_know": dk, "response": None if dk else 0})
        assert r.status_code == 200, r.text
        last = r.json()
        if last["done"]:
            return ids, last
    raise AssertionError("the check never stopped")


def test_fit_band_drops_from_cse_to_mechanical_and_the_plan_gains_outside_steps(client):
    w = world()
    cse = client.get(f"/api/engine2/{DEV}/fit-band").json()
    # The packaged Software goal includes outside skills even for a CS learner.
    assert 0 < cse["band"] < 1 and cse["outside_steps"] and cse["extra_hours"] > 0
    old = w.store.profile(DEV)
    try:
        w.store.update_profile(old.model_copy(update={"programme": "B.Tech Mechanical Engineering"}))
        me = client.get(f"/api/engine2/{DEV}/fit-band").json()
    finally:
        w.store.update_profile(old)
    assert me["total_n"] == cse["total_n"] and me["covered_n"] < cse["covered_n"]
    assert me["band"] < cse["band"] and me["band"] < 0.5
    assert len(me["outside_steps"]) + me["outside_more"] > len(cse["outside_steps"]) + cse["outside_more"]
    assert me["extra_hours"] > cse["extra_hours"] and f"{me['percent']}%" in me["words"]
    assert "extra hours" in me["words"]


def test_a_mechanical_dev_student_has_a_lower_band_than_a_cse_one_on_the_same_goal(client):
    a, b = client.get("/api/engine2/N01/fit-band").json(), client.get(f"/api/engine2/{DEV}/fit-band").json()
    assert a["goal_id"] == b["goal_id"] == "GOAL_SDE" and a["band"] < b["band"]


def test_unknown_student_is_404(client):
    assert client.get("/api/engine2/NOPE/fit-band").status_code == 404
    assert client.post("/api/engine2/NOPE/rapid-fire/next").status_code == 404


def test_dev_profile_reaches_a_first_plan_with_3_to_8_tested_items(client):
    _reset_rapid(DEV)
    v0 = world().latest(DEV)[0]
    ids, last = _drive(client, DEV, right_every=2)
    assert 3 <= len(ids) <= 8
    wk = last["week_one"]
    assert wk["tested_items"] == len(ids)
    assert wk["version"] >= v0
    assert client.post(f"/api/engine2/{DEV}/rapid-fire/next").json()["done"] is True  # stays done


def test_same_inputs_same_questions(client):
    _reset_rapid(DEV)
    first, _ = _drive(client, DEV, right_every=2)
    _reset_rapid(DEV)
    second, _ = _drive(client, DEV, right_every=2)
    assert first == second


def test_an_overclaimer_is_never_proven_by_the_engine(client):
    """The engine's own state, not our card words: claim 0.95 on the 60 heaviest skills, replay so the priors see it,
    miss every question, then no claimed skill may be proficiency_demonstrated (Proven = Intermediate)."""
    sid, w = "S026", world()
    old = w.store.profile(sid)
    goal = w.kg.goals[old.goal_id]
    top = sorted(goal.targets, key=lambda m: (-goal.weights.get(m, 1.0), m))[:60]
    try:
        w.store.update_profile(old.model_copy(update={"self_declared_skills": {m: 0.95 for m in top}}))
        w.store.replay(sid)
        _reset_rapid(sid)
        ids, _ = _drive(client, sid)  # every answer a miss
        end = client.post(f"/api/engine2/{sid}/rapid-fire/next").json()
        states = w.states(sid)
        proven = [m for m in top if m in states and states[m].proficiency_demonstrated]
        asked = {c["skill"] for c in end["cards"] if c["status"] == "Beginner"}
        missed_proven = [m for m in asked if m in proven]
    finally:
        w.store.update_profile(old)
        w.store.replay(sid)
    assert ids and {c["status"] for c in end["cards"]} <= {"untested", "Beginner"} and len(asked) == len(ids)
    assert not missed_proven, f"a skill the student missed shows Proven: {missed_proven}"
    assert not proven, f"claims alone proved skills in the engine (finding for tech-2): {proven[:5]}"


def test_a_reset_leaves_no_stale_done_record(client):
    _reset_rapid(DEV)
    _drive(client, DEV)
    client.post("/api/admin/reset")  # engine store back to version 1; our tables still say done at a newer version
    n = client.post(f"/api/engine2/{DEV}/rapid-fire/next").json()
    assert n["done"] is False and n["progress"]["asked"] == 0


def test_a_wrong_question_id_is_refused(client):
    _reset_rapid(DEV)
    client.post(f"/api/engine2/{DEV}/rapid-fire/next")
    r = client.post(f"/api/engine2/{DEV}/rapid-fire/answer", json={"item_id": "quiz_nope__x", "dont_know": True})
    assert r.status_code == 409
