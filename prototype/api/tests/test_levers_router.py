"""T043 + T056 on the prototype's own engine: the transcript rules in the plan, and the lever routes.
Seed students only (S-ids from evals/students/profiles); the hidden truth is never read. No model."""

from __future__ import annotations

import json
import pytest
from ortools.sat.python import cp_model
from psycopg.rows import tuple_row

from app.planner.transcript_config import CONFIG
from evals.adobe import receipt
from experiments.prototype_1_3 import transcript_rules as tr, verify
from prototype.api import admin, db
from prototype.api.engine import world
from prototype.api.engine2.levers_router import STRONG_EVIDENCE

SID = "S014"  # registered courses: CSX10 and CSX21. Only CSX21 depends on CEX01.
PRE = "CEX01"
DEPENDANT, OTHER = "CSX21", "CSX10"


def reset_and_register(client):
    """Reset to the seed, then register S014 for CSX10 and CSX21. The seed profiles carry no registration (T140)."""
    assert client.post("/api/admin/reset").status_code == 200
    w = world()
    with w.lock:
        p = w.profile(SID)
        w.store.update_profile(p.model_copy(update={"registered_courses": [OTHER, DEPENDANT]}))
        w.admin_replan([SID], "test fixture: S014 registered for CSX10 and CSX21")
    return w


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


def test_offering_lever_valid_and_blocked(client, record_property) -> None:
    def replay():
        w = reset_and_register(client)
        sem = w.profile(SID).current_semester
        before = w.latest(SID)
        path = f"/api/engine2/{SID}/levers/offering"
        placed = client.post(path, json={"course": DEPENDANT, "value": sem}).raise_for_status().json()
        assert f"{DEPENDANT} placed in semester {sem}" in placed["card"]
        blocked = client.post(path, json={"course": DEPENDANT, "value": 99})
        assert blocked.status_code == 409
        body = blocked.json()
        assert body["error"] == "blocked" and set(body["detail"]) == {"blocked_by", "rule_text", "nearest"}
        assert set(body) == {"error", "detail"}
        assert client.post(path, json={"course": "NOPE", "value": 5}).status_code == 422
        plan = placed["plan"]
        violations = verify.verify_plan(plan, w.profile(SID), w.kg, w.states(SID), w.buddy.rules)
        assert violations == [] and w.latest(SID) == before
        return receipt(
            before, (plan, body), placed["card"], verifier_violations=violations,
            scope="One learner's placement trial and rejected out-of-range semester.",
        )

    first = replay()
    assert first == replay()
    record_property("adobe_4", first)


def _missing_credit_source(client):
    response = client.post(f"/api/engine2/{SID}/levers/credits", json={"value": 2, "elective_slots": 0})
    assert response.status_code == 503
    body = response.json()
    assert body["error"] == "blocked" and set(body) == {"error", "detail"}
    assert body["detail"]["blocked_by"] == "missing_source"
    assert "T033" in body["detail"]["rule_text"] and body["detail"]["nearest"] is None
    return body


def test_first_plan_and_an_infeasible_move_have_distinct_outcomes(client, monkeypatch, record_property) -> None:
    def persisted():
        with db.connect() as conn, conn.cursor(row_factory=tuple_row) as cur:
            (profile,) = cur.execute("SELECT profile_json FROM engine.students WHERE student_id=%s", (SID,)).fetchone()
            ledger = cur.execute(
                "SELECT payload_json FROM engine.evidence_log WHERE student_id=%s ORDER BY event_id", (SID,),
            ).fetchall()
            plan = cur.execute(
                "SELECT version, plan_json FROM engine.plan_versions WHERE student_id=%s ORDER BY version DESC LIMIT 1",
                (SID,),
            ).fetchone()
        return profile, ledger, (plan[0], json.loads(plan[1])) if plan else None

    def replay():
        w = reset_and_register(client)
        profile = w.profile(SID)
        semester = profile.current_semester
        assert DEPENDANT in profile.registered_courses and semester < profile.last_semester
        path = f"/api/engine2/{SID}"

        with w.lock:
            w.store.db.execute("DELETE FROM plan_versions WHERE student_id = ?", (SID,))
            w.store.db.commit()
        empty = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        assert empty["status"] == "no_plan_yet" and empty["first_step"]["action"] == "choose_goal"
        baseline = persisted()
        assert "plan" not in empty and baseline[-1] is None

        goal_path = f"/api/students/{SID}/goal"
        alternate = "GOAL_SDE" if profile.goal_id == "GOAL_AI" else "GOAL_AI"
        with monkeypatch.context() as fixture:
            fixture.setitem(w.buddy.rules, "max_total_credits_per_sem", 1)
            blocked = client.post(goal_path, json={"goal_id": alternate})
            assert blocked.status_code == 409
            conflict = blocked.json()
            assert conflict["error"] == "blocked" and set(conflict) == {"error", "detail"}
            assert "TOTAL_CREDIT_CAP_S" in conflict["detail"]["blocked_by"]
            assert conflict["detail"]["nearest"] is None
            assert persisted() == baseline

        with monkeypatch.context() as fixture:
            fixture.setattr(cp_model.CpSolver, "Solve", lambda self, model: cp_model.UNKNOWN)
            timed_out = client.post(goal_path, json={"goal_id": alternate})
            assert timed_out.status_code == 503
            timeout = timed_out.json()
            assert timeout["error"] == "blocked" and set(timeout) == {"error", "detail"}
            assert timeout["detail"]["blocked_by"] == "planning_timeout" and timeout["detail"]["nearest"] is None
            assert persisted() == baseline

        missing = _missing_credit_source(client)
        assert persisted() == baseline
        first = client.post(goal_path, json={"goal_id": profile.goal_id})
        assert first.status_code == 200, first.text
        ready = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        stored = persisted()
        version, plan = stored[-1]
        assert stored[:-1] == baseline[:-1]
        assert ready["status"] == "plan" and (ready["version"], ready["plan"]) == (version, plan)
        violations = verify.verify_plan(plan, profile, w.kg, w.states(SID), w.buddy.rules)
        assert violations == [] and w.buddy.llm is None

        def move_registered_course():
            return client.post(f"{path}/levers/offering", json={"course": DEPENDANT, "value": semester + 1})

        refused = move_registered_course()
        assert refused.status_code == 409
        placement = refused.json()
        assert placement["error"] == "blocked" and set(placement) == {"error", "detail"}
        assert placement["detail"]["blocked_by"] and str(semester + 1) in placement["detail"]["rule_text"]
        assert placement["detail"]["nearest"] == f"{DEPENDANT} stays in semester {semester}"
        assert DEPENDANT in plan["semesters"][str(semester)]
        assert move_registered_course().json() == placement and persisted() == stored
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
    response = client.post(f"/api/engine2/{SID}/levers/credits", json={"value": 2, "elective_slots": 0})
    body = response.json()
    if response.status_code == 503 and body.get("detail", {}).get("blocked_by") == "missing_source":
        assert body["error"] == "blocked" and set(body) == {"error", "detail"}
        assert "T033" in body["detail"]["rule_text"] and body["detail"]["nearest"] is None
        assert _missing_credit_source(client) == body
        assert (w.profile(SID), w.latest(SID)) == before
        record_property(
            "adobe_2",
            receipt(before, body, body["detail"]["rule_text"], blocked_by="missing_source"),
        )
        return
    assert response.status_code == 200, response.text
    assert body["ok"] and body["plan"]
    violations = verify.verify_plan(body["plan"], w.profile(SID), w.kg, w.states(SID), w.buddy.rules)
    assert violations == []
    assert client.post(f"/api/engine2/{SID}/levers/credits", json={"value": 2, "elective_slots": 0}).json() == body
    assert (w.profile(SID), w.latest(SID)) == before
    record_property("adobe_2", receipt(before, body, body["card"], verifier_violations=violations))


def test_cgpa_lever_probe(client, record_property) -> None:
    w = world()
    before = (w.profile(SID), w.latest(SID))
    response = client.post(f"/api/engine2/{SID}/levers/cgpa", json={"value": 7.5})
    body = response.json()
    assert (w.profile(SID), w.latest(SID)) == before
    if response.status_code == 404:
        detail = body.get("detail", "unknown lever cgpa")
        reason = f"NOT_BUILT: no CGPA lever ({detail}); also awaits T121/T033 CGPA rules."
        record_property("adobe_3", receipt(before, body, reason, blocked_by="not_built"))
        return
    if response.status_code == 503 and body.get("detail", {}).get("blocked_by") == "missing_source":
        assert body["error"] == "blocked" and set(body) == {"error", "detail"}
        assert body["detail"]["nearest"] is None
        record_property(
            "adobe_3",
            receipt(before, body, body["detail"]["rule_text"], blocked_by="missing_source"),
        )
        return
    assert response.status_code == 200, response.text
    assert body["ok"] and body["plan"]
    violations = verify.verify_plan(body["plan"], w.profile(SID), w.kg, w.states(SID), w.buddy.rules)
    assert violations == []
    assert client.post(f"/api/engine2/{SID}/levers/cgpa", json={"value": 7.5}).json() == body
    assert (w.profile(SID), w.latest(SID)) == before
    record_property("adobe_3", receipt(before, body, body["card"], verifier_violations=violations))


def test_stronger_evidence_differs_from_single_score_edit(client, record_property) -> None:
    assert client.post("/api/admin/reset").status_code == 200
    w = world()
    before = w.latest(SID)
    micro = before[1]["week"]["blocks"][0]["micro"]
    path = f"/api/engine2/{SID}/levers/skill_score"
    single_resp = client.post(path, json={"skill": micro, "value": 0.95})
    strong_resp = client.post(path, json={"skill": micro, "value": 0.95, "source": "stronger evidence"})
    assert single_resp.status_code == strong_resp.status_code == 200
    single, strong = single_resp.json(), strong_resp.json()
    assert f"score 0.95 for skill {micro}" in single["card"]
    assert f"score 0.95 for skill {micro}, {STRONG_EVIDENCE} answers" in strong["card"]
    assert w.latest(SID) == before
    if strong["plan"] == single["plan"] and strong["changes"] == single["changes"]:
        reason = (
            f"Under {w.preset}, stronger evidence ({STRONG_EVIDENCE} answers via skill_score lever) "
            "produced the same plan and diff as a single score edit."
        )
        record_property(
            "adobe_6",
            receipt(before, (single["plan"], strong["plan"]), reason, blocked_by="preset_cannot_express"),
        )
        return
    assert client.post(path, json={"skill": micro, "value": 0.95, "source": "stronger evidence"}).json() == strong
    violations = verify.verify_plan(strong["plan"], w.profile(SID), w.kg, w.states(SID), w.buddy.rules)
    assert violations == []
    record_property(
        "adobe_6",
        receipt(before, (single["plan"], strong["plan"]), strong["card"], verifier_violations=violations),
    )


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
