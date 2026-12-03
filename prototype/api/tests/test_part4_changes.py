"""Part 4 against the database: the dry run, proposals, the change log on every write route, put back, the tool
executor and loop, nudges, and the onboarding guide."""

from __future__ import annotations

import pytest

from prototype.api import db, planlog, proposals


def _w():
    from prototype.api.engine import world

    return world()


def _sid(i: int) -> str:
    ids = list(_w().student_ids)
    return ids[i % len(ids)]


def _student_with_week(start: int) -> str:
    w = _w()
    ids = list(w.student_ids)
    for k in range(len(ids)):
        s = ids[(start + k) % len(ids)]
        if w.latest(s)[1].get("week", {}).get("blocks"):
            return s
    raise AssertionError("no student has a week")


def _droppable(w, sid: str) -> str | None:
    p = w.profile(sid)
    plan = w.latest(sid)[1]
    req = set(plan.get("programme", {}).get("required", []))
    for s, cs in sorted(plan["semesters"].items(), reverse=True):
        for c in cs:
            if c not in req and c not in p.registered_courses:
                return c
    return None


# ---------------- the dry run ----------------

def test_a_preview_leaves_the_live_student_untouched_and_no_copy_behind(client):
    w = _w()
    sid = _sid(70)
    v0 = w.latest(sid)[0]
    p0 = w.profile(sid).model_dump()
    ev0 = len(w.store.events(sid))
    pv = w.preview(sid, "set_hours", {"hours_per_week": max(1, int(w.profile(sid).weekly_hours_available // 2))})
    assert pv["valid"] and pv["version_from"] == v0
    assert w.latest(sid)[0] == v0 and w.profile(sid).model_dump() == p0 and len(w.store.events(sid)) == ev0
    rows = w.store.db.execute("SELECT count(*) FROM students WHERE student_id LIKE '%~%'").fetchone()[0]
    assert rows == 0


def test_a_compulsory_course_is_invalid_with_no_card(client):
    w = _w()
    sid = _sid(71)
    req = w.latest(sid)[1].get("programme", {}).get("required", [])
    if not req:
        pytest.skip("no compulsory course in this plan")
    out = proposals.create(w, sid, "reject_course", {"code": req[0]}, origin="student_request", reason="drop it")
    assert out["status"] == "invalid" and "compulsory" in out["blocked_by"]


# ---------------- proposals and the ask/undo rule ----------------

def test_an_exact_hours_request_waits_for_approval_then_is_logged(client):
    w = _w()
    sid = _sid(72)
    h = w.profile(sid).weekly_hours_available
    new = 6.0 if h != 6 else 7.0
    out = proposals.create(w, sid, "set_hours", {"hours_per_week": new}, origin="student_request",
                           reason="set hours", request_text=f"set my hours to {new:g}")
    assert out["status"] == "proposed" and out["card"]["control"] == "ask"  # chat changes always ask (case 6 off)
    assert w.profile(sid).weekly_hours_available == h  # nothing moved before the tap
    out = proposals.approve(w, sid, out["id"])
    assert w.profile(sid).weekly_hours_available == new
    m = planlog.meta(sid)[out["version"]]
    assert m["kind"] == "set_hours" and m["inputs_before"]["weekly_hours_available"] == h


def test_a_goal_change_asks_and_a_professor_goal_change_is_refused(client):
    w = _w()
    sid = _sid(73)
    other = next(g for g in w.kg.goals if g != w.profile(sid).goal_id)
    asked = proposals.create(w, sid, "change_goal", {"goal_id": other}, origin="student_request", reason="switch",
                             request_text=f"switch my goal to {other}")
    assert asked["status"] == "proposed" and asked["card"]["only_you"]
    refused = proposals.create(w, sid, "change_goal", {"goal_id": other}, origin="professor", reason="switch")
    assert refused["status"] == "refused"


def test_an_untrusted_turn_cannot_propose(client):
    w = _w()
    out = proposals.create(w, _sid(74), "set_hours", {"hours_per_week": 5}, origin="student_request", reason="x",
                           untrusted=True)
    assert out["status"] == "refused" and "pasted" in out["blocked_by"]


def test_a_stale_approval_previews_again(client):
    w = _w()
    sid = _sid(75)
    h = w.profile(sid).weekly_hours_available
    out = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 1}, origin="professor", reason="more time")
    assert out["status"] == "proposed"
    w.apply(sid, "set_hours", {"hours_per_week": h + 2})  # the plan moves under the card
    again = proposals.approve(w, sid, out["id"])
    assert proposals.get(out["id"])["status"] == "stale" and again.get("stale") == out["id"]


def test_declining_writes_one_goals_memory(client):
    from prototype.api import memory_store

    w = _w()
    sid = _sid(76)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
    h = w.profile(sid).weekly_hours_available
    out = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 3}, origin="professor", reason="more")
    proposals.decline(w, sid, out["id"], "not_enough_time")
    rows = [r for r in memory_store.rows(sid) if r["name"].startswith("declined-")]
    assert len(rows) == 1 and rows[0]["type"] == "goals" and "not enough time" in rows[0]["description"].lower()


def test_a_chat_request_goes_through_the_proposal_path(client):
    w = _w()
    sid = _sid(77)
    other = next(g for g in w.kg.goals.values() if g.id != w.profile(sid).goal_id)
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": f"switch my goal to {other.name}"}).json()
    assert r["kind"] == "change" and r["proposal"]["only_you"], r
    assert r["proposal"]["id"] and {a["type"] for a in r["actions"]} >= {"approve_proposal", "decline_proposal"}
    lst = client.get(f"/api/students/{sid}/proposals").json()
    assert any(p["id"] == r["proposal"]["id"] for p in lst)  # the dock rebuilds its buttons from this


# ---------------- the change log and putting back ----------------

def test_every_write_route_leaves_a_meta_row(client):
    w = _w()
    sid = _student_with_week(78)
    topic = w.latest(sid)[1]["week"]["blocks"][0]["micro"]
    h = w.profile(sid).weekly_hours_available
    r = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": (h % 30) + 2})
    assert r.status_code == 200
    routes = [r.json()]
    other = next(g for g in w.kg.goals if g != w.profile(sid).goal_id)
    r = client.post(f"/api/students/{sid}/goal", json={"goal_id": other})
    assert r.status_code == 200
    routes.append(r.json())
    code = _droppable(w, sid)
    if code:
        r = client.post(f"/api/students/{sid}/reject-course", json={"code": code})
        if r.status_code == 200:
            routes.append(r.json())
    r = client.post(f"/api/sim/{sid}/week", json={"quality": "weak"})
    assert r.status_code == 200
    metas = planlog.meta(sid)
    for out in routes:
        if out.get("changed"):
            assert out["version"] in metas, out
    for v in range(r.json()["version_from"] + 1, r.json()["version_to"] + 1):
        assert metas[v]["origin"] == "evidence"
    assert topic


def test_hours_put_back_restores_the_old_value_and_hides_the_older_entry(client):
    w = _w()
    sid = _sid(79)
    h = w.profile(sid).weekly_hours_available
    a = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 5}).json()
    if not a.get("changed"):
        pytest.skip("halving the hours didn't change this plan")
    b = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 9}).json()
    log = {e["version"]: e for e in client.get(f"/api/students/{sid}/plan-log").json()["entries"]}
    if b.get("changed"):
        assert not log[a["version"]]["can_put_back"] and log[a["version"]]["status"] == "changed_again"
        out = client.post(f"/api/students/{sid}/plan-log/{b['version']}/put-back").json()
    else:
        out = client.post(f"/api/students/{sid}/plan-log/{a['version']}/put-back").json()
    if out["status"] == "proposed":
        out = client.post(f"/api/students/{sid}/proposals/{out['id']}/approve").json()
    assert out["status"] == "applied"
    assert w.profile(sid).weekly_hours_available == (5 if b.get("changed") else h)
    m = planlog.meta(sid)[out["version"]]
    assert m["kind"] == "revert" and m["reverts"] in (a["version"], b.get("version"))


def test_evidence_entries_cannot_be_put_back_and_take_an_objection(client):
    w = _w()
    sid = _sid(80)
    r = client.post(f"/api/sim/{sid}/week", json={"quality": "weak"}).json()
    if r["version_to"] == r["version_from"]:
        pytest.skip("the simulated week made no new version")
    v = r["version_to"]
    e = next(x for x in client.get(f"/api/students/{sid}/plan-log").json()["entries"] if x["version"] == v)
    assert e["who"] == "From your answers" and not e["can_put_back"] and e["why_not"]
    assert client.post(f"/api/students/{sid}/plan-log/{v}/put-back").status_code == 422
    assert client.post(f"/api/students/{sid}/plan-log/{v}/object", json={"note": "Q3 was right"}).status_code == 200
    assert planlog.meta(sid)[v]["objection"] == "Q3 was right"


def test_a_put_back_never_changes_the_evidence_log(client):
    w = _w()
    sid = _sid(81)
    ev0 = len(w.store.events(sid))
    a = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 4}).json()
    if not a.get("changed"):
        pytest.skip("no change to put back")
    client.post(f"/api/students/{sid}/plan-log/{a['version']}/put-back")
    assert len(w.store.events(sid)) == ev0


# ---------------- tools ----------------

def test_tools_refuse_non_read_calls_on_untrusted_turns_and_never_raise(client):
    from prototype.api import tools

    w = _w()
    ctx = tools.Ctx(w=w, sid=_sid(82), untrusted=True)
    assert "pasted" in tools.run(ctx, "propose_change", {"kind": "set_hours", "payload": {"hours_per_week": 3},
                                                         "reason": "x"})["error"]
    assert "no tool called" in tools.run(ctx, "delete_everything", {})["error"]
    assert "bad arguments" in tools.run(ctx, "look_up", {"nope": 1})["error"]
    assert "JSON object" in tools.run(ctx, "recall", {"_unparsed": "x"})["error"]
    ok = tools.run(ctx, "look_up", {"what": "readiness"})
    assert "error" not in ok
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_tool_calls WHERE student_id=%s", (ctx.sid,))
        assert cur.fetchone()["n"] >= 5


def test_with_tools_unsupported_the_reply_is_todays(client, monkeypatch):
    from prototype.api import llm, professor

    monkeypatch.setattr(professor, "tools_on", lambda llm: False)
    monkeypatch.delenv("LLM_FAKE", raising=False)  # "today's reply" is the template: no model, not the fake one
    monkeypatch.setattr(llm, "_llm", None)
    sid = _sid(83)
    r = client.post("/api/professor/turn", json={"student_id": sid,
                                                 "text": "if I drop a course can I still graduate on time?"}).json()
    assert r["intent"] == "open_question" and r["source"] == "template"


class _Res:
    def __init__(self, ok=True, text=""):
        self.ok, self.text, self.error_kind, self.fake, self.cached = ok, text, None, False, False


class _LoopLLM:
    """Asks for a tool every round: the round cap must end it with a forced text answer."""

    class ds:
        llm_fake = False
        llm_model = "openrouter/openai/gpt-5.4-mini"

    def __init__(self):
        self.tool_rounds, self.text_calls = 0, 0
        self.door = self

    def complete_tools(self, *, call_type, messages, tools):
        self.tool_rounds += 1
        return _Res(), [{"id": f"c{self.tool_rounds}", "name": "look_up", "arguments": {"what": "readiness"},
                         "raw": '{"what":"readiness"}'}]

    def messages(self, kind, msgs, **k):
        self.text_calls += 1
        return _Res(text="Your plan is on track."), None

    def _count(self, *a):
        pass

    def note_fallback(self, *a):
        pass


def test_the_loop_holds_its_round_cap(client, monkeypatch):
    from prototype.api import professor

    stub = _LoopLLM()
    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    r = client.post("/api/professor/turn", json={"student_id": _sid(84),
                                                 "text": "if I drop a course can I still graduate on time?"}).json()
    # LOOP_MAX_CALLS 4 (6.4): three tool rounds (look-up, check, propose), then a forced text answer
    assert stub.tool_rounds == professor.LOOP_MAX_CALLS - 1 == 3 and stub.text_calls == 1
    assert r["detail"]["loop_tools"] == ["look_up"]


# ---------------- nudges ----------------

def test_a_new_session_with_a_note_starts_with_a_nudge_and_limits_hold(client):
    from prototype.api import nudges, threads

    sid = _sid(85)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_nudges WHERE student_id=%s", (sid,))
        cur.execute("UPDATE p1_threads SET status='closed' WHERE student_id=%s AND status='open'", (sid,))
        cur.execute("INSERT INTO p1_session_notes (student_id, thread_id, kind, note, source) VALUES "
                    "(%s, %s, 'dock', 'Asked: why stacks before trees\nLesson: 3 of 4 right', 'code') "
                    "ON CONFLICT DO NOTHING", (sid, f"nt{sid}"[:12]))
    th = threads.open_or_resume(sid, "dock", None)
    got = nudges.ready(sid)
    assert got and got[0]["moment"] == "session_start" and "Last time" in got[0]["text"]
    for _ in range(5):
        nudges._raise(sid, "evidence", {}, "First try, no hint. That one's yours.", th["id"])
    assert len(nudges.ready(sid)) <= nudges.PER_SESSION


def test_guilt_words_never_reach_a_nudge(client):
    from prototype.api import nudges

    assert nudges._raise(_sid(86), "evidence", {}, "You missed this one again.") is None


# ---------------- the onboarding guide ----------------

def test_the_guide_falls_back_to_the_form_with_no_model_and_answers_asides(client):
    d = client.post("/api/onboarding").json()
    r = client.post(f"/api/onboarding/{d['id']}/guide", json={"step": "time", "text": "around 10 hours, evenings"})
    assert r.status_code == 200 and r.json()["mode"] == "form_only"
    a = client.post(f"/api/onboarding/{d['id']}/ask", json={"text": "what is a stack?", "step": "time"}).json()
    assert a["text"] and a["resume"]["target"]["step"] == "time"
