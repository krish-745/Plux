"""T043 + T056 on the prototype's own engine: the transcript rules in the plan, and the lever routes.
Seed students only (S-ids from evals/students/profiles); the hidden truth is never read. No model."""

from __future__ import annotations

import json
from contextlib import closing

import pytest
from ortools.sat.python import cp_model

from app.planner.transcript_config import CONFIG
from evals.adobe import receipt
from experiments.prototype_1_3 import transcript_rules as tr, verify
from prototype.api import admin
from prototype.api.engine import P1Store, world
from prototype.api.tests.test_adobe_levers_persisted import SCHEMA, lever, logged, snapshot, tap, undo

SID = "S014"  # registered courses: CSX10 and CSX21. Only CSX21 depends on CEX01.
PRE = "CEX01"
DEPENDANT, OTHER = "CSX21", "CSX10"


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
    assert any(f"{PRE} grade 0.6" in blk["time_change"]["because"][0] for blk in low["week"]["blocks"]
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


def test_goal_lever_names_the_edit(lever) -> None:
    client, w, sid = lever
    other = "ALTERNATE"
    path = f"/api/engine2/{sid}/levers/goal"
    r = client.post(path, json={"value": other})
    assert r.status_code == 200 and f"changed from {w.profile(sid).goal_id} to {other}" in r.json()["card"]
    assert client.post(path, json={"value": "G-NOPE"}).status_code == 422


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


def test_offering_lever_valid_and_blocked(lever, record_property) -> None:
    client, w, sid = lever

    def replay():
        profile, (_, original), ledger = snapshot(w, sid)
        course = "SYN101"
        sem = 3 if course not in original["semesters"].get("3", []) else 2
        preview_path = f"/api/engine2/{sid}/levers/offering"
        live_path = f"/api/students/{sid}/levers/offering"
        preview = client.post(preview_path, json={"course": course, "value": sem}).raise_for_status().json()
        assert f"{course} placed in semester {sem}" in preview["card"]
        assert snapshot(w, sid)[1][1] == original
        placed = tap(client, sid, "offering", course=course, value=sem)
        blocked = client.post(live_path, json={"course": course, "value": 99})
        assert blocked.status_code == 409
        body = blocked.json()
        assert body["error"] == "blocked" and set(body["detail"]) == {"blocked_by", "rule_text", "nearest"}
        assert set(body) == {"error", "detail"}
        assert client.post(live_path, json={"course": "NOPE", "value": 5}).status_code == 422
        saved, (version, plan), evidence = snapshot(w, sid)
        assert saved == profile.model_copy(update={"placement_requests": {course: sem}})
        assert evidence == ledger and plan == placed["plan"] == preview["plan"]
        logged(sid, placed)
        undo(client, sid, version)
        reverted_profile, (_, reverted_plan), reverted_evidence = snapshot(w, sid)
        assert (reverted_profile, reverted_plan, reverted_evidence) == (profile, original, ledger)
        return receipt(
            (profile, original, ledger), (saved, plan, body), placed["change"]["reason"],
            verifier_violations=[], scope="One synthetic learner's saved placement, refusal and undo.",
        )

    first = replay()
    assert first == replay()
    record_property("adobe_4", first)


def _missing_credit_source(client, sid=SID):
    response = client.post(f"/api/engine2/{sid}/levers/credits", json={"value": 2, "elective_slots": 0})
    assert response.status_code == 503
    body = response.json()
    assert body["error"] == "blocked" and set(body) == {"error", "detail"}
    assert body["detail"]["blocked_by"] == "missing_source"
    assert "T033" in body["detail"]["rule_text"] and body["detail"]["nearest"] is None
    return body


def test_first_plan_and_an_infeasible_move_have_distinct_outcomes(lever, monkeypatch, record_property) -> None:
    client, w, sid = lever
    course = "SYN100"

    def persisted(w):
        with closing(P1Store(w.kg, w.store.calib, schema=SCHEMA).db) as conn:
            (profile,) = conn.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
            ledger = conn.execute(
                "SELECT payload_json FROM evidence_log WHERE student_id=? ORDER BY event_id", (sid,),
            ).fetchall()
            plan = conn.execute(
                "SELECT version,plan_json FROM plan_versions WHERE student_id=? ORDER BY version DESC LIMIT 1", (sid,),
            ).fetchone()
        return profile, ledger, (plan[0], json.loads(plan[1])) if plan else None

    def replay():
        profile = w.profile(sid)
        semester = profile.current_semester
        assert course in profile.registered_courses and semester < profile.last_semester
        path = f"/api/engine2/{sid}"

        with w.lock:
            w.store.db.execute("DELETE FROM plan_versions WHERE student_id = ?", (sid,))
            w.store.db.commit()
        empty = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        assert empty["status"] == "no_plan_yet" and empty["first_step"]["action"] == "choose_goal"
        baseline = persisted(w)
        assert "plan" not in empty and baseline[-1] is None

        goal_path = f"/api/students/{sid}/goal"
        alternate = "ALTERNATE"
        with monkeypatch.context() as fixture:
            fixture.setitem(w.buddy.rules, "max_total_credits_per_sem", 1)
            blocked = client.post(goal_path, json={"goal_id": alternate})
            assert blocked.status_code == 409
            conflict = blocked.json()
            assert conflict["error"] == "blocked" and set(conflict) == {"error", "detail"}
            assert "TOTAL_CREDIT_CAP_S" in conflict["detail"]["blocked_by"]
            assert conflict["detail"]["nearest"] is None
            assert persisted(w) == baseline

        with monkeypatch.context() as fixture:
            fixture.setattr(cp_model.CpSolver, "Solve", lambda self, model: cp_model.UNKNOWN)
            timed_out = client.post(goal_path, json={"goal_id": alternate})
            assert timed_out.status_code == 503
            timeout = timed_out.json()
            assert timeout["error"] == "blocked" and set(timeout) == {"error", "detail"}
            assert timeout["detail"]["blocked_by"] == "solver_unknown" and timeout["detail"]["nearest"] is None
            assert persisted(w) == baseline

        missing = _missing_credit_source(client, sid)
        assert persisted(w) == baseline
        first = client.post(goal_path, json={"goal_id": profile.goal_id})
        assert first.status_code == 200, first.text
        ready = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        stored = persisted(w)
        version, plan = stored[-1]
        assert stored[:-1] == baseline[:-1]
        assert ready["status"] == "plan" and (ready["version"], ready["plan"]) == (version, plan)
        violations = verify.verify_plan(plan, profile, w.kg, w.states(sid), w.buddy.rules)
        assert violations == [] and w.buddy.llm is None

        def move_registered_course():
            return client.post(f"{path}/levers/offering", json={"course": course, "value": semester + 1})

        refused = move_registered_course()
        assert refused.status_code == 409
        placement = refused.json()
        assert placement["error"] == "blocked" and set(placement) == {"error", "detail"}
        assert placement["detail"]["blocked_by"] and str(semester + 1) in placement["detail"]["rule_text"]
        assert placement["detail"]["nearest"] == f"{course} stays in semester {semester}"
        assert course in plan["semesters"][str(semester)]
        assert move_registered_course().json() == placement and persisted(w) == stored
        return receipt(
            baseline, (stored, empty, conflict, timeout, missing, placement), conflict["detail"]["rule_text"],
            verifier_violations=violations, missing_source=missing["detail"], conflict=conflict["detail"],
            timeout=timeout["detail"], nearest=placement["detail"]["nearest"],
            scope="Synthetic conflicting cap, injected timeout and the runtime’s missing-source response.",
        )

    first = replay()
    assert first == replay()
    record_property("adobe_8", first)


def test_credits_lever_needs_the_rule_rows(client, record_property) -> None:
    w = world()
    before = (w.profile(SID), w.latest(SID))
    body = _missing_credit_source(client)
    assert _missing_credit_source(client) == body
    assert (w.profile(SID), w.latest(SID)) == before
    record_property("adobe_2", receipt(before, body, body["detail"]["rule_text"]))


def test_errors_and_the_plan_route(client) -> None:
    assert client.post("/api/engine2/NOBODY/levers/study_time", json={"value": 0.5}).status_code == 404
    assert client.post(f"/api/engine2/{SID}~x/levers/study_time", json={"value": 0.5}).status_code == 404
    assert client.post(f"/api/engine2/{SID}/levers/nonsense", json={"value": 1}).status_code == 404
    assert client.post(f"/api/engine2/{SID}/levers/study_time", json={}).status_code == 422
    r = client.get(f"/api/engine2/{SID}/plan-or-blocked")
    assert r.status_code == 200 and r.json()["status"] == "plan" and r.json()["plan"]["week"]["blocks"]
    assert client.get("/api/engine2/NOBODY/plan-or-blocked").status_code == 404


@pytest.mark.parametrize("kind", ["study_time", "goal"])
def test_every_card_starts_with_the_edit(lever, kind: str) -> None:
    client, _, sid = lever
    value = 0.5 if kind == "study_time" else "ALTERNATE"
    response = client.post(f"/api/engine2/{sid}/levers/{kind}", json={"value": value}).raise_for_status()
    assert response.json()["card"].startswith("Edit: ")
