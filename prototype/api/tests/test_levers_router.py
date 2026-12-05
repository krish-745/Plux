"""T043 + T056 on the prototype's own engine: the transcript rules in the plan, and the lever routes.
Seed students only (S-ids from evals/students/profiles); the hidden truth is never read. No model."""

from __future__ import annotations

import json

import pytest
from ortools.sat.python import cp_model

from app.planner.transcript_config import CONFIG
from evals.adobe import receipt
from experiments.prototype_1_3 import transcript_rules as tr, verify
from prototype.api import admin
from prototype.api.engine import world
from prototype.api.engine2 import levers_router

SID = "S014"
COURSE_SID = "S030"  # CSE semester 5, taking CSX21, which depends on CEX01.
GRADE_SID = "S026"  # CSE semester 5, with lessons and bridge checks for CSX20.
OTHER_SID = "S028"  # CSE semester 3, taking CSX10, which does not depend on CEX01.
PRE = "CEX01"
REGISTERED_COURSE, GRADED_COURSE, OTHER = "CSX21", "CSX20", "CSX10"


def week_minutes(plan: dict, course: str) -> dict[str, int]:
    return {b["micro"]: round(sum(i["minutes"] for i in b["items"])) for b in plan["week"]["blocks"]
            if b.get("course") == course}


def twin(w, grade: float, sid: str = GRADE_SID) -> dict:
    """Replan a student copy after varying PRE and setting the other prerequisites of GRADED_COURSE to neutral."""
    cid = admin._copy(w, sid, "tw")
    try:
        p = w.profile(cid)
        done = {c: (0.8 if c in w.kg.courses[GRADED_COURSE].prereqs else g) for c, g in p.completed_courses.items()}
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
    b, lo, hi = (lessons(p, GRADED_COURSE) for p in (base, low, high))
    assert b and lo and hi
    assert {pct for _, pct in b.values()} == {None}  # a neutral grade changes nothing
    assert {pct for _, pct in lo.values()} == {CONFIG.low_boost_pct}
    assert {pct for _, pct in hi.values()} == {-CONFIG.high_cut_pct}
    # the week is full, so a longer lesson can swap which topics fit; where the same topic is in both weeks, it
    # takes more minutes after the lower grade than after the higher one
    common = set(lo) & set(hi)
    assert common and all(lo[t][0] > hi[t][0] for t in common)
    # Apply the same grade edits to an earlier course that does not have this prerequisite.
    o_base = week_minutes(twin(w, 0.8, OTHER_SID), OTHER)
    for grade in (0.6, 0.95):
        o_arm = week_minutes(twin(w, grade, OTHER_SID), OTHER)
        same = set(o_base) & set(o_arm)
        assert same and {t: o_base[t] for t in same} == {t: o_arm[t] for t in same}
    assert any(f"{PRE} grade 0.6" in blk["time_change"]["because"][0] for blk in low["week"]["blocks"]
               if "time_change" in blk)
    assert low["week"]["minutes"] <= low["week"]["budget_minutes"]
    assert any(blk["reason"] == "BRIDGE_VERIFY" and blk.get("course") == GRADED_COURSE
               for blk in high["week"]["blocks"])


def test_same_snapshot_same_plan_twice(client) -> None:
    w = world()
    assert twin(w, 0.6) == twin(w, 0.6)


def test_a_grade_never_makes_a_topic_proven(client) -> None:
    w = world()
    before = {k: v.proficiency_demonstrated for k, v in w.store.states(GRADE_SID).items()}
    twin(w, 0.99)
    assert {k: v.proficiency_demonstrated for k, v in w.store.states(GRADE_SID).items()} == before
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
    sid = COURSE_SID

    def replay():
        assert client.post("/api/admin/reset").status_code == 200
        w = world()
        sem = w.profile(sid).current_semester
        before = w.latest(sid)
        path = f"/api/engine2/{sid}/levers/offering"
        placed = client.post(path, json={"course": REGISTERED_COURSE, "value": sem}).raise_for_status().json()
        assert f"{REGISTERED_COURSE} placed in semester {sem}" in placed["card"]
        blocked = client.post(path, json={"course": REGISTERED_COURSE, "value": 99})
        assert blocked.status_code == 409
        body = blocked.json()
        assert body["error"] == "blocked" and set(body["detail"]) == {"blocked_by", "rule_text", "nearest"}
        assert set(body) == {"error", "detail"}
        assert client.post(path, json={"course": "NOPE", "value": 5}).status_code == 422
        plan = placed["plan"]
        violations = verify.verify_plan(plan, w.profile(sid), w.kg, w.states(sid), w.buddy.rules)
        assert violations == [] and w.latest(sid) == before
        return receipt(
            before, (plan, body), placed["card"], verifier_violations=violations,
            scope="One learner's placement trial and rejected out-of-range semester.",
        )

    first = replay()
    assert first == replay()
    record_property("adobe_4", first)


def test_first_plan_and_an_infeasible_move_have_distinct_outcomes(client, monkeypatch, record_property) -> None:
    sid = COURSE_SID

    def persisted(w):
        conn = w.store.db  # the engine store is Postgres behind pgshim (6.4), which takes these queries as written
        (profile,) = conn.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
        ledger = conn.execute(
            "SELECT payload_json FROM evidence_log WHERE student_id=? ORDER BY event_id", (sid,),
        ).fetchall()
        plan = conn.execute(
            "SELECT version,plan_json FROM plan_versions WHERE student_id=? ORDER BY version DESC LIMIT 1", (sid,),
        ).fetchone()
        return profile, ledger, (plan[0], json.loads(plan[1])) if plan else None

    def replay():
        assert client.post("/api/admin/reset").status_code == 200
        w = world()
        profile = w.profile(sid)
        semester = profile.current_semester
        assert REGISTERED_COURSE in profile.registered_courses and semester < profile.last_semester
        path = f"/api/engine2/{sid}"

        with w.lock:
            w.store.db.execute("DELETE FROM plan_versions WHERE student_id = ?", (sid,))
            w.store.db.commit()
        empty = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        assert empty["status"] == "no_plan_yet" and empty["first_step"]["action"] == "choose_goal"
        baseline = persisted(w)
        assert "plan" not in empty and baseline[-1] is None

        goal_path = f"/api/students/{sid}/goal"
        alternate = next(goal for goal in sorted(w.kg.goals) if goal != profile.goal_id)
        with monkeypatch.context() as fixture:
            fixture.setitem(w.buddy.rules, "max_total_credits_per_sem", 1)
            # since fix-rules the published T033 cap wins over the rules dict, so squeeze that one too
            from experiments.prototype_1_3 import ordinance
            fixture.setattr(ordinance, "to_graph_credits", lambda value: 1)
            blocked = client.post(goal_path, json={"goal_id": alternate})
            assert blocked.status_code == 409, (blocked.status_code, blocked.text)
            conflict = blocked.json()
            assert conflict["error"] == "blocked" and set(conflict) == {"error", "detail"}
            # the published ordinance check (R001) or the solver's credit cap may be the one that refuses it
            assert any(code in conflict["detail"]["blocked_by"] for code in ("TOTAL_CREDIT_CAP_S", "R001"))
            assert conflict["detail"]["nearest"] is None
            assert persisted(w) == baseline

        with monkeypatch.context() as fixture:
            fixture.setattr(cp_model.CpSolver, "Solve", lambda self, model: cp_model.UNKNOWN)
            timed_out = client.post(goal_path, json={"goal_id": alternate})
            assert timed_out.status_code == 503
            timeout = timed_out.json()
            assert timeout["error"] == "blocked" and set(timeout) == {"error", "detail"}
            assert timeout["detail"]["blocked_by"] == "planning_timeout" and timeout["detail"]["nearest"] is None
            assert persisted(w) == baseline

        assert persisted(w) == baseline
        first = client.post(goal_path, json={"goal_id": profile.goal_id})
        assert first.status_code == 200, first.text
        assert first.json()["control"] == "log_only" and first.json()["undo"] is None
        ready = client.get(f"{path}/plan-or-blocked").raise_for_status().json()
        stored = persisted(w)
        version, plan = stored[-1]
        assert stored[:-1] == baseline[:-1]
        assert ready["status"] == "plan" and (ready["version"], ready["plan"]) == (version, plan)
        violations = verify.verify_plan(plan, profile, w.kg, w.states(sid), w.buddy.rules)
        assert violations == [] and w.buddy.llm is None

        def move_registered_course():
            return client.post(f"{path}/levers/offering", json={"course": REGISTERED_COURSE, "value": semester + 1})

        refused = move_registered_course()
        assert refused.status_code == 409
        placement = refused.json()
        assert placement["error"] == "blocked" and set(placement) == {"error", "detail"}
        assert placement["detail"]["blocked_by"] and str(semester + 1) in placement["detail"]["rule_text"]
        assert placement["detail"]["nearest"] == f"{REGISTERED_COURSE} stays in semester {semester}"
        assert REGISTERED_COURSE in plan["semesters"][str(semester)]
        assert move_registered_course().json() == placement and persisted(w) == stored
        return receipt(
            baseline, (stored, empty, conflict, timeout, placement), conflict["detail"]["rule_text"],
            verifier_violations=violations, conflict=conflict["detail"],
            timeout=timeout["detail"], nearest=placement["detail"]["nearest"],
            scope="Synthetic conflicting cap, injected timeout and the runtime’s missing-source response.",
        )

    first = replay()
    assert first == replay()
    record_property("adobe_8", first)


def _unchanged(w, sid, before) -> bool:
    return (w.profile(sid), w.latest(sid)) == before


def test_credits_lever_replans_within_the_rules_or_refuses_with_the_best_option(client, record_property) -> None:
    w = world()
    before = (w.profile(GRADE_SID), w.latest(GRADE_SID))
    path = f"/api/engine2/{GRADE_SID}/levers/credits"
    total = levers_router.rule_levers.plan_credits(w, before[1][1])  # latest() is (version, plan)

    fits = client.post(path, json={"value": total})
    assert fits.status_code == 200, fits.text
    ok = fits.json()
    assert ok["limits"]["remaining_credits"]["rule"] == "REMAINING_CREDITS"
    assert "unsourced, needs confirmation" in ok["limits"]["remaining_credits"]["source"]
    assert ok["card"].startswith("Edit: remaining credits limited to")

    refused = client.post(path, json={"value": 5})
    assert refused.status_code == 409, refused.text
    body = refused.json()
    assert body["error"] == "blocked" and set(body) == {"error", "detail"}
    detail = body["detail"]
    assert "REMAINING_CREDITS" in detail["blocked_by"]  # the solver names the ceiling; programme rules may or may not join it
    assert "unsourced, needs confirmation" in detail["rule_text"] and detail["nearest"]
    assert client.post(path, json={"value": 5}).json() == body  # deterministic
    assert _unchanged(w, GRADE_SID, before)  # a preview writes nothing

    slots = client.post(path, json={"elective_slots": 0})
    assert slots.status_code == 200, slots.text
    assert slots.json()["limits"]["elective_slots"]["asked"] == 0
    assert "open elective slots left" in slots.json()["card"]
    assert client.post(path, json={}).status_code == 422
    assert client.post(path, json={"value": -1}).status_code == 422
    assert _unchanged(w, GRADE_SID, before)
    record_property("adobe_2", receipt(before, (ok, body), detail["rule_text"]))


def test_cgpa_lever_probe(client, record_property) -> None:
    w = world()
    before = (w.profile(GRADE_SID), w.latest(GRADE_SID))
    path = f"/api/engine2/{GRADE_SID}/levers/minor"
    high = client.post(path, json={"value": 9, "minor": "business-studies"})
    low = client.post(path, json={"value": 6.5, "minor": "business-studies"})
    assert high.status_code == low.status_code == 200, (high.text, low.text)
    up, down = high.json()["eligibility"], low.json()["eligibility"]
    assert [m["eligible"] for m in up["minors"]] == [True]
    assert [m["eligible"] for m in down["minors"]] == [False]
    reason = down["minors"][0]["reason"]
    assert "CGPA_BELOW_MIN (6.5 < 7.5)" in reason and "R012" in reason
    assert low.json()["card"].startswith("Edit: CGPA ") and "not eligible" in low.json()["card"]
    assert up["cgpa_after"] == 9 and down["cgpa_after"] == 6.5
    every = client.post(path, json={"value": 6.5}).json()["eligibility"]
    assert every["eligible_count"] == 0 and every["minors"]
    assert client.post(path, json={"value": 11}).status_code == 422
    assert client.post(path, json={"value": "Computing"}).status_code == 422
    assert client.post(path, json={"value": 8, "minor": "nonsense"}).status_code == 422
    assert _unchanged(w, GRADE_SID, before)
    record_property("adobe_3", receipt(before, (high.json(), low.json()), reason))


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
