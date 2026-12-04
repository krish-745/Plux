"""Onboarding Stage A and the onboarding check (prototype 1.1, W2 and W3), against the real engine and graph."""

from __future__ import annotations

import pytest

ANSWER_FIELDS = {"answer", "solution", "correct", "key"}
PROGRAMME = "B.Tech in Computer Science and Engineering"


def _right(item_id):
    """The right response for a question, from the server's own key (the test plays a student who knows it)."""
    from prototype.api import kg_read

    key, _ = kg_read.key_for(kg_read.question_id(item_id))
    if key.format == "mcq":
        return next(iter(key.correct))
    if key.format == "msq":
        return sorted(key.correct)
    return str(key.correct)


def _wrong(item_id, fmt, options):
    from prototype.api import kg_read

    key, _ = kg_read.key_for(kg_read.question_id(item_id))
    if fmt == "mcq":
        return next(i for i in range(len(options)) if i not in key.correct)
    if fmt == "msq":
        return [i for i in range(len(options)) if i not in key.correct][:1] or [0]
    return str(float(key.correct) + 1000)


def _start(client, semester=3, goal="GOAL_SDE", claims=None, not_passed=(), name="Asha", programme=PROGRAMME):
    d = client.post("/api/onboarding").json()["id"]
    steps = [
        ("consent", {"adult": True, "store_answers": True}),
        ("who", {"name": name}),
        ("background", {"programme": programme, "semester": semester, "not_passed": list(not_passed)}),
        ("goals", {"lead": goal, "others": []}),
    ]
    for step, value in steps:
        r = client.patch(f"/api/onboarding/{d}", json={"step": step, "value": value})
        assert r.status_code == 200, r.text
    if claims is not None:
        r = client.patch(f"/api/onboarding/{d}", json={"step": "claims", "value": {"levels": claims}})
        assert r.status_code == 200, r.text
    return d


def _run_check(client, d, answer="right"):
    asked = []
    for _ in range(20):
        q = client.post(f"/api/onboarding/{d}/check/next").json()
        if q["done"]:
            return asked, q
        assert not (ANSWER_FIELDS & set(q["question"])), "the key must never reach the browser before answering"
        it = q["question"]
        if answer == "dont_know":
            body = {"item_id": it["item_id"], "dont_know": True, "seconds": 5}
        else:
            resp = _right(it["item_id"]) if answer == "right" else _wrong(it["item_id"], it["format"], it["options"])
            body = {"item_id": it["item_id"], "response": resp, "seconds": 20}
        r = client.post(f"/api/onboarding/{d}/check/answer", json=body)
        assert r.status_code == 200, r.text
        asked.append((q["subject"]["code"], it["item_id"], r.json()["correct"]))
    raise AssertionError("the check never ended")


def _finish(client, d, hours=6):
    for step, value in (("time", {"hours_per_week": hours, "session_minutes": 25, "learn_by": ["short_video"]}),
                        ("voice", {"voice": "warm"})):
        assert client.patch(f"/api/onboarding/{d}", json={"step": step, "value": value}).status_code == 200
    r = client.post(f"/api/onboarding/{d}/finish")
    assert r.status_code == 200, r.text
    return r.json()


def test_options_offer_goals_cores_and_checkable_subjects(client):
    o = client.get("/api/onboarding/options", params={"semester": 3, "goal_id": "GOAL_SDE"}).json()
    assert {g["id"] for g in o["mapped_goals"]} == {"GOAL_SDE", "GOAL_AI", "GOAL_DESIGNER", "GOAL_FOUNDER", "GOAL_GATE_CS", "GOAL_QUANT"}
    assert any(not g["mapped"] for g in o["goals"])
    assert o["past_cores"] and all(c["semester"] < 3 for c in o["past_cores"])
    assert sum(s["checkable"] for s in o["subjects"]) >= 4


def test_a_name_with_digits_is_refused(client):
    d = client.post("/api/onboarding").json()["id"]
    r = client.patch(f"/api/onboarding/{d}", json={"step": "who", "value": {"name": "21CS1042"}})
    assert r.status_code == 422


def test_full_onboarding_reaches_a_valid_first_plan_with_tested_evidence(client):
    o = client.get("/api/onboarding/options", params={"semester": 3, "goal_id": "GOAL_SDE"}).json()
    claim = next(s["code"] for s in o["subjects"] if s["checkable"] and s["semester"] and s["semester"] >= 3)
    d = _start(client, claims={claim: "comfortable"})
    asked, end = _run_check(client, d, "right")
    assert 1 <= len(asked) <= 8
    per = {}
    for code, _, _ in asked:
        per[code] = per.get(code, 0) + 1
    assert asked[0][0] == claim, "a claimed subject is checked first"
    assert per[claim] in (2, 3)
    assert all(n == 2 for code, n in per.items() if code != claim), "ordinary checks stop after two passes"
    out = _finish(client, d)
    sid = out["student_id"]
    assert sid.startswith("U")
    students = {s["id"]: s for s in client.get("/api/students").json()}
    assert students[sid]["joined"] and students[sid]["name"] == "Asha"
    m = client.get(f"/api/students/{sid}/model").json()
    assert len(m["evidence"]) == len(asked), "every graded check answer is evidence, nothing else"
    if per[claim] == 3:
        placement_items = {item_id for code, item_id, _ in asked if code == claim}
        tested = {row["topic"] for row in m["evidence"] if row["item_id"] in placement_items}
        assert len(placement_items) == 3 and len(tested) == 1
        assert tested <= {row["topic"] for row in m["topics"] if row["state"] == "proven"}
        week = client.get(f"/api/students/{sid}/plan/week").json()
        assert not tested.intersection(block["topic"] for block in week["blocks"])
    rv = out["reveal"]
    assert rv["checked"] and all(c["right"] == c["asked"] for c in rv["checked"])
    assert rv["plan"]["semesters"] >= 1
    sem = client.get(f"/api/students/{sid}/plan/semester").json()
    planned = {c["code"] for s in sem["semesters"] for c in s["courses"]}
    assert not planned & set(sem["completed"]), "a passed course is never planned again"


def test_dont_know_everywhere_ends_quickly_and_says_so(client):
    d = _start(client, semester=3, claims={})
    asked, end = _run_check(client, d, "dont_know")
    assert asked and len(asked) <= 8
    assert all(s["level"] == "needs_work" for s in end["summary"])
    out = _finish(client, d)
    assert all(c["right"] == 0 for c in out["reveal"]["checked"])


def test_a_semester_one_student_with_no_claims_has_nothing_to_check(client):
    d = _start(client, semester=1, claims={})
    asked, end = _run_check(client, d)
    assert asked == [] and end["summary"] == []
    out = _finish(client, d)
    assert out["reveal"]["checked"] == [] and out["reveal"]["plan"]["semesters"] >= 1


def test_not_sure_needs_the_sharpen_step_before_finishing(client):
    d = _start(client, goal="not_sure")
    st = client.get(f"/api/onboarding/{d}").json()
    assert st["next_step"] == "sharpen"
    r = client.patch(f"/api/onboarding/{d}", json={"step": "claims", "value": {"levels": {}}})
    assert r.status_code == 200
    for step, value in (("time", {"hours_per_week": 5, "session_minutes": 20}), ("voice", {"voice": "brief"})):
        client.patch(f"/api/onboarding/{d}", json={"step": step, "value": value})
    assert client.post(f"/api/onboarding/{d}/finish").status_code == 409
    assert client.patch(f"/api/onboarding/{d}", json={"step": "sharpen", "value": {"choice": "GOAL_AI"}}).status_code == 200
    client.patch(f"/api/onboarding/{d}", json={"step": "claims", "value": {"levels": {}}})
    _run_check(client, d)
    out = _finish(client, d)
    assert out["reveal"]["goal_id"] == "GOAL_AI"


def test_an_unmapped_goal_is_kept_or_swapped_openly(client):
    d = _start(client, goal="GOAL_CIVIL_SERVICES")
    assert client.get(f"/api/onboarding/{d}").json()["next_step"] == "sharpen"
    assert client.patch(f"/api/onboarding/{d}", json={"step": "sharpen", "value": {"choice": "GOAL_SDE"}}).status_code == 200
    client.patch(f"/api/onboarding/{d}", json={"step": "claims", "value": {"levels": {}}})
    _run_check(client, d)
    out = _finish(client, d)
    assert out["reveal"]["goal_id"] == "GOAL_SDE" and out["reveal"]["wanted_goal"] == "Civil services"


def test_unticked_core_is_not_counted_as_passed(client):
    o = client.get("/api/onboarding/options", params={"semester": 3}).json()
    drop = o["past_cores"][0]["code"]
    d = _start(client, semester=3, claims={}, not_passed=[drop])
    _run_check(client, d)
    out = _finish(client, d)
    sem = client.get(f"/api/students/{out['student_id']}/plan/semester").json()
    assert drop not in sem["completed"]
    assert out["reveal"]["not_passed"] == [drop]


def test_answering_a_question_that_was_not_asked_is_refused(client):
    d = _start(client, semester=3, claims={})
    q = client.post(f"/api/onboarding/{d}/check/next").json()
    assert not q["done"]
    r = client.post(f"/api/onboarding/{d}/check/answer", json={"item_id": "quiz_nope__x", "response": 0})
    assert r.status_code == 409


def test_stage_b_grades_replan_as_a_student_change(client):
    d = _start(client, semester=3, claims={})
    _run_check(client, d)
    out = _finish(client, d)
    sid = out["student_id"]
    sem = client.get(f"/api/students/{sid}/plan/semester").json()
    code, failed = sem["completed"][0], sem["completed"][1]
    from prototype.api.engine import world

    r = client.post(f"/api/students/{sid}/profile", json={"grades": {code: 9}, "credit_headroom": 18})
    assert r.status_code == 200, r.text
    p = world().profile(sid)
    assert p.completed_courses[code] == 0.9 and p.next_sem_credit_headroom == 18
    # an F means the course isn't passed after all: it comes back into the plan, as a student change
    r = client.post(f"/api/students/{sid}/profile", json={"grades": {failed: 3}})
    assert r.status_code == 200 and r.json()["changed"], r.text
    assert r.json()["version"] > out["reveal"]["plan"]["version"]
    assert r.json()["change"]["trigger"] == "you_changed_it"  # S1: plain key, never T5_STUDENT_OVERRIDE
    assert failed not in client.get(f"/api/students/{sid}/plan/semester").json()["completed"]
    bad = client.post(f"/api/students/{sid}/profile", json={"grades": {"CSX99": 9}})
    assert bad.status_code == 422


def test_an_onboarded_student_survives_a_restart_and_a_reset_removes_them(client):
    from prototype.api import engine

    d = _start(client, semester=2, claims={})
    _run_check(client, d)
    sid = _finish(client, d)["student_id"]
    v = client.get(f"/api/students/{sid}/plan/semester").json()["version"]
    engine._world = None  # a restart: the World is rebuilt from the stores
    assert sid in {s["id"] for s in client.get("/api/students").json()}
    assert client.get(f"/api/students/{sid}/plan/semester").json()["version"] == v
    client.post("/api/admin/reset")
    assert sid not in {s["id"] for s in client.get("/api/students").json()}
    assert client.get(f"/api/students/{sid}/today").status_code == 404


@pytest.mark.parametrize("step,value", [
    ("consent", {"adult": False, "store_answers": True}),
    ("background", {"programme": "Unknown diploma", "semester": 3}),
    ("goals", {"lead": "GOAL_NOPE"}),
    ("time", {"hours_per_week": 0, "session_minutes": 25}),
])
def test_bad_answers_are_refused_plainly(client, step, value):
    d = client.post("/api/onboarding").json()["id"]
    r = client.patch(f"/api/onboarding/{d}", json={"step": step, "value": value})
    assert r.status_code == 422


ME = "B.Tech in Mechanical Engineering"


def test_a_new_mechanical_student_onboards_onto_the_mechanical_curriculum_and_cse_sees_no_me_courses(client):
    from prototype.api.engine import world

    own = world().kg.seed["course_programmes"]  # first-year courses are shared by every programme
    cse = client.get("/api/onboarding/options?semester=5").json()
    assert cse["past_cores"] and all("cse" in own[c["code"]] for c in cse["past_cores"])
    me = client.get(f"/api/onboarding/options?semester=5&programme={ME}").json()
    assert me["past_cores"] and all("me" in own[c["code"]] for c in me["past_cores"])
    assert {c["code"] for c in me["past_cores"]} != {c["code"] for c in cse["past_cores"]}
    d = _start(client, semester=3, programme=ME, claims={})
    _run_check(client, d)
    out = _finish(client, d)
    sid = out["student_id"]
    sem = client.get(f"/api/students/{sid}/plan/semester").json()
    codes = [c["code"] for s in sem["semesters"] for c in s["courses"]]
    assert sum(c.startswith("ME") for c in codes) >= len(codes) // 2, codes[:8]
