"""T043 + T056 on the prototype's own engine: the transcript rules in the plan, and the lever routes.
Seed students only (S-ids from evals/students/profiles); the hidden truth is never read. No model."""

from __future__ import annotations

import pytest

from app.planner.transcript_config import CONFIG
from experiments.prototype_1 import transcript_rules as tr
from prototype.api import admin
from prototype.api.engine import world

SID = "S004"  # current courses: CSX12 (no prerequisites) and CSX25 (11 prerequisites, CEX01 among them)
PRE = "CEX01"
DEPENDANT, OTHER = "CSX25", "CSX12"


def week_minutes(plan: dict, course: str) -> dict[str, int]:
    return {b["micro"]: round(sum(i["minutes"] for i in b["items"])) for b in plan["week"]["blocks"]
            if b.get("course") == course}


def twin(w, grade: float) -> dict:
    """A copy of the student with every prerequisite of the dependant at a neutral grade except PRE, then re-planned."""
    cid = admin._copy(w, SID, "tw")
    try:
        p = w.profile(cid)
        done = {c: (0.8 if c in w.kg.courses[DEPENDANT].prereqs else g) for c, g in p.completed_courses.items()}
        done[PRE] = grade
        w.store.update_profile(p.model_copy(update={"completed_courses": done}))
        w.admin_replan([cid], "admin edited the profile: completed_courses")  # no replay: only the rule moves
        return w.latest(cid)[1]
    finally:
        admin._drop(w, cid)


def lessons(plan: dict, course: str) -> dict[str, tuple[int, int | None]]:
    """The course's lesson blocks (checks are not scaled): topic -> (minutes, percent change stamped on it)."""
    return {b["micro"]: (round(sum(i["minutes"] for i in b["items"])), b.get("time_change", {}).get("pct"))
            for b in plan["week"]["blocks"] if b["reason"] == "COURSE_PATH" and b.get("course") == course}


def test_twin_lower_prerequisite_grade_gives_more_minutes_and_nothing_else_moves(client) -> None:
    w = world()
    base, low, high = twin(w, 0.8), twin(w, 0.6), twin(w, 0.95)
    b, lo, hi = (lessons(p, DEPENDANT) for p in (base, low, high))
    assert b and lo and hi
    assert {pct for _, pct in b.values()} == {None}  # a neutral grade changes nothing
    assert {pct for _, pct in lo.values()} == {CONFIG.low_boost_pct}
    assert {pct for _, pct in hi.values()} == {-CONFIG.high_cut_pct}
    # the week is full, so a longer lesson can swap which topics fit; where the same topic is in both weeks, it
    # takes more minutes after the lower grade than after the higher one
    common = set(lo) & set(hi)
    assert common and all(lo[t][0] > hi[t][0] for t in common)
    for arm in (low, high):  # every other course's block, present in both weeks, has the same minutes
        o_base, o_arm = week_minutes(base, OTHER), week_minutes(arm, OTHER)
        same = set(o_base) & set(o_arm)
        assert same and {t: o_base[t] for t in same} == {t: o_arm[t] for t in same}
    assert any("CEX01 grade 0.6" in blk["time_change"]["because"][0] for blk in low["week"]["blocks"]
               if "time_change" in blk)
    assert low["week"]["minutes"] <= low["week"]["budget_minutes"]
    assert any(blk["reason"] == "BRIDGE_VERIFY" and blk.get("course") == DEPENDANT for blk in high["week"]["blocks"])


def test_same_snapshot_same_plan_twice(client) -> None:
    w = world()
    assert twin(w, 0.6) == twin(w, 0.6)


def test_a_grade_never_makes_a_topic_proven(client) -> None:
    w = world()
    before = {k: v.proficiency_demonstrated for k, v in w.store.states(SID).items()}
    twin(w, 0.99)
    assert {k: v.proficiency_demonstrated for k, v in w.store.states(SID).items()} == before
    assert tr.band(0.99) == "high"  # and a high grade only shortens the lesson; the check stays in the week


def test_the_real_student_is_untouched_by_a_lever(client) -> None:
    w = world()
    v0, plan0 = w.latest(SID)
    r = client.post(f"/api/engine2/{SID}/levers/study_time", json={"value": 0.5})
    assert r.status_code == 200
    assert w.latest(SID) == (v0, plan0)
    assert [s for s in w.student_ids if "~" in s] == []


def test_study_time_lever(client) -> None:
    r = client.post(f"/api/engine2/{SID}/levers/study_time", json={"value": 0.5})
    b = r.json()
    assert r.status_code == 200 and b["ok"] and "study time x0.5" in b["card"] and "hours a week" in b["card"]
    total = b["changes"]["week"]["total"]
    assert total[1] < total[0] and total[1] <= b["week"]["budget_minutes"]
    assert client.post(f"/api/engine2/{SID}/levers/study_time", json={"value": 0.5}).json() == b  # deterministic


def test_goal_lever_names_the_edit(client) -> None:
    w = world()
    other = next(g for g in sorted(w.buddy.kg.goals) if g != w.profile(SID).goal_id)
    r = client.post(f"/api/engine2/{SID}/levers/goal", json={"value": other})
    assert r.status_code == 200 and f"changed from {w.profile(SID).goal_id} to {other}" in r.json()["card"]
    assert client.post(f"/api/engine2/{SID}/levers/goal", json={"value": "G-NOPE"}).status_code == 422


def test_score_lever_low_then_stronger_evidence(client) -> None:
    w = world()
    micro = w.latest(SID)[1]["week"]["blocks"][0]["micro"]
    low = client.post(f"/api/engine2/{SID}/levers/skill_score", json={"skill": micro, "value": 0.1})
    strong = client.post(f"/api/engine2/{SID}/levers/skill_score",
                         json={"skill": micro, "value": 0.95, "source": "stronger evidence"})
    assert low.status_code == strong.status_code == 200
    assert f"score 0.1 for skill {micro}" in low.json()["card"]
    assert f"score 0.95 for skill {micro}, 3 answers" in strong.json()["card"]
    assert low.json()["card"] != strong.json()["card"]
    bad = client.post(f"/api/engine2/{SID}/levers/skill_score", json={"skill": "nope", "value": 0.1})
    assert bad.status_code == 422


def test_offering_lever_valid_and_blocked(client) -> None:
    w = world()
    sem = w.profile(SID).current_semester
    ok = client.post(f"/api/engine2/{SID}/levers/offering", json={"course": DEPENDANT, "value": sem})
    assert ok.status_code == 200 and f"{DEPENDANT} placed in semester {sem}" in ok.json()["card"]
    r = client.post(f"/api/engine2/{SID}/levers/offering", json={"course": DEPENDANT, "value": 99})
    assert r.status_code == 409
    body = r.json()
    assert body["error"] == "blocked" and set(body["detail"]) == {"blocked_by", "rule_text", "nearest"}
    assert "items" not in body and "plan" not in body  # never a plan
    assert client.post(f"/api/engine2/{SID}/levers/offering", json={"course": "NOPE", "value": 5}).status_code == 422


def test_credits_lever_needs_the_rule_rows(client) -> None:
    r = client.post(f"/api/engine2/{SID}/levers/credits", json={"value": 10})
    assert r.status_code == 503 and "T033" in r.json()["detail"]


def test_errors_and_the_plan_route(client) -> None:
    assert client.post("/api/engine2/NOBODY/levers/study_time", json={"value": 0.5}).status_code == 404
    assert client.post(f"/api/engine2/{SID}~x/levers/study_time", json={"value": 0.5}).status_code == 404
    assert client.post(f"/api/engine2/{SID}/levers/nonsense", json={"value": 1}).status_code == 404
    assert client.post(f"/api/engine2/{SID}/levers/study_time", json={}).status_code == 422
    r = client.get(f"/api/engine2/{SID}/plan-or-blocked")
    assert r.status_code == 200 and r.json()["status"] == "plan" and r.json()["plan"]["week"]["blocks"]
    assert client.get("/api/engine2/NOBODY/plan-or-blocked").status_code == 404


@pytest.mark.parametrize("kind", ["study_time", "goal"])
def test_every_card_starts_with_the_edit(client, kind: str) -> None:
    w = world()
    value = 0.5 if kind == "study_time" else next(g for g in sorted(w.buddy.kg.goals) if g != w.profile(SID).goal_id)
    assert client.post(f"/api/engine2/{SID}/levers/{kind}", json={"value": value}).json()["card"].startswith("Edit: ")
