"""LLM v2 step 7 (AGT-05, 04c §3 "Disagreeing"): Plux pushes back from data, not mood. Code works out the concerns
(hours below what the plan needs, a prerequisite not yet proven) and every place a change or a start is offered carries
them: propose_change results (dry run and real) for the model, the code-built Change card reply, and the Practise button.
The deadline concern waits for deadlines in the engine (decided 2026-12-01)."""

from __future__ import annotations

from prototype.api.tests.test_no_half_turns import _clear, _sid, _w


def _busy_sid(start: int) -> str:
    """A student with a planned week, so fewer hours really drop topics (an empty week has nothing to lose)."""
    from prototype.api import views

    w = _w()
    for i in range(start, start + 60):
        sid = _sid(i)
        if views.week(w, sid)["minutes"] > 120 and w.profile(sid).weekly_hours_available > 2:
            return sid
    raise AssertionError("no student with a planned week")


def _unready_topic(w, sid):
    from prototype.api import views

    proven = views.proven_set(w, sid)
    for tid in sorted(w.kg.micro):
        reqs = list(w.kg.micro[tid].get("requires") or [])
        if reqs and any(r not in proven for r in reqs) and tid not in proven:
            return tid, [r for r in reqs if r not in proven]
    raise AssertionError("no topic with a missing prerequisite")


def _free_topic(w, sid):
    for tid in sorted(w.kg.micro):
        if not (w.kg.micro[tid].get("requires") or []):
            return tid
    raise AssertionError("no topic without prerequisites")


def test_a_start_with_a_missing_prerequisite_has_a_concern(client):
    from prototype.api import concerns

    w, sid = _w(), _sid(201)
    tid, missing = _unready_topic(w, sid)
    got = concerns.for_start(w, sid, tid)
    assert [c["kind"] for c in got] == ["prereq_skipped"]
    assert got[0]["missing"] == missing and got[0]["words"]
    assert concerns.for_start(w, sid, _free_topic(w, sid)) == []


def test_fewer_hours_that_drop_topics_have_a_concern(client):
    from prototype.api import concerns

    w, sid = _w(), _busy_sid(202)
    now = float(w.profile(sid).weekly_hours_available)
    assert now > 1, "this student should study more than an hour a week"
    got = concerns.for_change(w, sid, "set_hours", {"hours_per_week": 1})
    assert [c["kind"] for c in got] == ["hours_short"] and got[0]["asked"] == 1 and got[0]["dropped"]
    assert "drop out of your plan" in got[0]["words"]
    assert concerns.for_change(w, sid, "set_hours", {"hours_per_week": now + 2}) == []  # more time costs nothing


def test_the_model_sees_the_concerns_in_its_tool_results(client):
    from prototype.api import tools

    w, sid = _w(), _busy_sid(203)
    _clear(sid)
    ctx = tools.Ctx(w=w, sid=sid, origin="student_request", request_text="set my hours to 1")
    chk = tools.run(ctx, "propose_change", {"kind": "set_hours", "reason": "r", "dry_run": True,
                                            "payload": {"hours_per_week": 1}})
    assert [c["kind"] for c in chk["concerns"]] == ["hours_short"]
    tid, _ = _unready_topic(w, sid)
    start = tools.run(ctx, "propose_change", {"kind": "start_topic", "reason": "r", "dry_run": True,
                                              "payload": {"topic": tid}})
    assert [c["kind"] for c in start["concerns"]] == ["prereq_skipped"] and "control" not in start
    prop = tools.run(ctx, "propose_change", {"kind": "set_hours", "payload": {"hours_per_week": 1}, "reason": "busy"})
    assert [c["kind"] for c in prop["concerns"]] == ["hours_short"]


def test_the_change_card_names_the_concern_before_the_change(client):
    w, sid = _w(), _busy_sid(204)
    _clear(sid)
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": "set my hours to 1 per week"}).json()
    assert r.get("proposal"), r["text"]
    assert [c["kind"] for c in r["proposal"]["concerns"]] == ["hours_short"]
    words = r["proposal"]["concerns"][0]["words"]
    assert words in r["text"] and r["text"].index(words) < r["text"].index("change")


def test_a_practise_button_for_an_unready_topic_says_what_to_prove_first(client):
    from prototype.api import concerns

    w, sid = _w(), _sid(205)
    tid, missing = _unready_topic(w, sid)
    actions = concerns.on_actions(w, sid, [{"type": "practise", "label": "Start it", "payload": {"topic": tid}},
                                            {"type": "open", "label": "See this week", "target": "plan?tab=week"}])
    assert actions[0]["concerns"][0]["kind"] == "prereq_skipped" and "concerns" not in actions[1]


def test_the_loop_prompt_asks_plux_to_name_each_concern():
    from prototype.api import professor

    assert "concerns" in professor.LOOP_INSTRUCTION
