"""The Professor routes can hand the web contract to Plux behind PLUX_CUTOVER."""

from __future__ import annotations

import json

from prototype.api.plux.agent import TurnOut


WEB_KEYS = {"thread_id", "turn_id", "kind", "intent", "text", "actions", "cites", "sources", "resume", "done"}


def _sid(client):
    return client.get("/api/students").json()[0]["id"]


def _fake(*args, **kwargs):
    return TurnOut(turn_id="agent-turn", lane="side" if kwargs.get("lane") == "side" else "main",
                   offered=[], sentences=["Agent reply."], cites=["N1"], resume_beat="Back to your lesson."
                   if kwargs.get("lane") == "side" else None)


def test_cutover_json_and_stream_keep_the_web_shape(client, monkeypatch):
    import prototype.api.main as main

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", _fake)
    sid = _sid(client)
    body = {"student_id": sid, "text": "/btw explain this", "client_turn_id": "c1", "thread_id": "thread-1"}
    reply = client.post("/api/professor/turn", json=body).json()
    assert WEB_KEYS <= reply.keys() and reply["done"] is True and reply["source"] == "agent"

    raw = client.post("/api/professor/turn/stream", json=body).text
    events = []
    for block in raw.strip().split("\n\n"):
        event = next((line[7:] for line in block.splitlines() if line.startswith("event: ")), None)
        data = next((line[6:] for line in block.splitlines() if line.startswith("data: ")), None)
        if event:
            events.append((event, json.loads(data)))
    assert [name for name, _ in events][:2] == ["ack", "status"]
    assert events[-1][0] == "final" and WEB_KEYS <= events[-1][1].keys()


def test_cutover_off_uses_professor(client, monkeypatch):
    import prototype.api.main as main

    monkeypatch.delenv("PLUX_CUTOVER", raising=False)
    called = {}

    def professor(*args, **kwargs):
        called["yes"] = True
        return {"kind": "words", "text": "Professor reply.", "intent": "smalltalk", "source": "rules",
                "actions": [], "cites": [], "detail": None}

    monkeypatch.setattr(main.professor, "turn", professor)
    sid = _sid(client)
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "hello"}).json()
    assert called["yes"] and reply["source"] == "rules"


CASES = [
    ("plain", {"text": "What is a derivative?"}),
    ("practice", {"text": "I don't get this step", "page": {"screen": "practice", "topic": "T1"}}),
    ("btw", {"text": "/btw what does that word mean?"}),
    ("roleplay_start", {"text": "let's role play an interview"}),
    ("roleplay_end", {"text": "/end"}),
    ("plan_change", {"text": "move my exam to next month and cut Sundays"}),
]


def _events(raw):
    out = []
    for block in raw.strip().split("\n\n"):
        event = next((l[7:] for l in block.splitlines() if l.startswith("event: ")), None)
        data = next((l[6:] for l in block.splitlines() if l.startswith("data: ")), None)
        if event:
            out.append((event, json.loads(data)))
    return out


def test_cutover_real_agent_shapes_match_the_professor(client, monkeypatch):
    sid = _sid(client)
    for name, extra in CASES:
        body = {"student_id": sid, **extra}
        monkeypatch.delenv("PLUX_CUTOVER", raising=False)
        old = client.post("/api/professor/turn", json=body)
        monkeypatch.setenv("PLUX_CUTOVER", "1")
        new = client.post("/api/professor/turn", json=body)
        assert new.status_code == 200, name
        reply = new.json()
        assert WEB_KEYS <= reply.keys(), name
        assert isinstance(reply["text"], str) and isinstance(reply["actions"], list), name
        if old.status_code == 200:
            assert set(old.json()) <= set(reply), name  # every key the Professor sends, the agent path sends too
        ev = _events(client.post("/api/professor/turn/stream", json=body).text)
        assert ev[0][0] == "ack" and ev[-1][0] == "final" and WEB_KEYS <= ev[-1][1].keys(), name


def test_cutover_off_the_record_still_works(client, monkeypatch):
    monkeypatch.setenv("PLUX_CUTOVER", "1")
    r = client.post("/api/professor/turn", json={"student_id": _sid(client), "text": "hi", "off_record": True})
    assert r.status_code == 200 and "off_record_id" in r.json()


def test_cutover_agent_failure_is_a_reply_not_an_error(client, monkeypatch):
    import prototype.api.main as main

    def boom(*a, **k):
        raise RuntimeError("x")

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", boom)
    r = client.post("/api/professor/turn", json={"student_id": _sid(client), "text": "hello"})
    assert r.status_code == 200 and r.json()["fallback"] is True and WEB_KEYS <= r.json().keys()


# ---- e2e step 7: the agent's plan change becomes the Professor's Change card (wbs/6.46) ----
def _agent(monkeypatch, *, writes=(), shows=(), fallback=False):
    import prototype.api.main as main

    def fake(*args, **kwargs):
        return TurnOut(turn_id="agent-turn", lane="main", offered=[], sentences=["I've proposed that change."],
                       writes=list(writes), shows=list(shows), fallback_used=fallback)

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", fake)


def _proposals(sid):
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_proposals WHERE student_id=%s", (sid,))
        return cur.fetchone()["n"]


def test_cutover_goal_change_is_a_card_the_student_approves(client, monkeypatch):
    import prototype.api.main as main

    w = main.world()
    sid = _sid(client)
    before = w.profile(sid).goal_id
    to = next(g for g in w.kg.goals if g != before)
    _agent(monkeypatch, writes=[{"kind": "change", "status": "proposed", "student_id": sid,
                                 "change": "change_goal", "args": {"card": None, "minutes": None, "steps": None,
                                                                   "goal": to}, "why": "the student asked"}])
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "switch my goal",
                                                     "thread_id": "t-goal"}).json()
    assert reply["kind"] == "change" and reply["proposal"]["applied"] is False, reply
    pid = reply["proposal"]["id"]
    assert reply["proposal"]["kind"] == "change_goal" and reply["proposal"]["only_you"] is True
    types = [a["type"] for a in reply["actions"]]
    assert types[:2] == ["approve_proposal", "decline_proposal"]
    assert reply["actions"][0]["payload"] == {"id": str(pid)}
    assert w.profile(sid).goal_id == before  # nothing changes until the student accepts

    out = client.post(f"/api/students/{sid}/proposals/{pid}/approve").json()
    assert out["status"] == "applied", out
    assert w.profile(sid).goal_id == to


def test_cutover_hours_change_streams_the_card_and_applies(client, monkeypatch):
    import prototype.api.main as main

    w = main.world()
    sid = _sid(client)
    version = w.latest(sid)[0]
    _agent(monkeypatch, writes=[{"kind": "profile", "status": "active", "student_id": sid,
                                 "fields": {"hours_per_week": 5}}])
    final = _events(client.post("/api/professor/turn/stream",
                                json={"student_id": sid, "text": "I only have 5 hours a week now"}).text)[-1]
    assert final[0] == "final"
    reply = final[1]
    p = reply["proposal"]
    assert reply["kind"] == "change" and p["kind"] == "set_hours" and p["payload"] == {"hours_per_week": 5.0}, reply
    if not p["applied"]:  # the control may ask first or apply with undo; either way the student ends with 5 hours
        assert reply["actions"][0] == {"type": "approve_proposal", "label": "Accept", "payload": {"id": str(p["id"])}}
        assert client.post(f"/api/students/{sid}/proposals/{p['id']}/approve").json()["status"] == "applied"
    else:
        assert reply["actions"][0]["type"] == "undo"
    assert w.profile(sid).weekly_hours_available == 5 and w.latest(sid)[0] > version


def test_cutover_impossible_change_says_why_with_no_chips(client, monkeypatch):
    sid = _sid(client)
    _agent(monkeypatch, writes=[{"kind": "profile", "status": "active", "student_id": sid,
                                 "fields": {"hours_per_week": 50}}])
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "give me 50 hours a week"}).json()
    assert reply["intent"] == "not_possible" and reply["proposal"] is None and reply["actions"] == []
    assert "proposed" not in reply["text"] and reply["text"].startswith("I can't do that")


def test_cutover_fallback_turn_creates_no_proposal(client, monkeypatch):
    sid = _sid(client)
    n = _proposals(sid)
    _agent(monkeypatch, fallback=True, writes=[{"kind": "profile", "status": "active", "student_id": sid,
                                                "fields": {"hours_per_week": 6}}])
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "6 hours a week"}).json()
    assert reply["proposal"] is None and reply["actions"] == [] and _proposals(sid) == n


def test_cutover_agent_kinds_with_no_engine_change_get_no_card(client, monkeypatch):
    sid = _sid(client)
    n = _proposals(sid)
    _agent(monkeypatch, writes=[{"kind": "change", "status": "proposed", "student_id": sid, "change": "pin_first",
                                 "args": {"card": "recursion", "minutes": None, "steps": None, "goal": None},
                                 "why": "x"}])
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "do recursion first"}).json()
    assert reply["proposal"] is None and reply["detail"]["unmapped_changes"] == ["pin_first"]
    assert _proposals(sid) == n


def test_cutover_shows_become_actions_the_web_app_handles(client, monkeypatch):
    import prototype.api.main as main

    topic = next(iter(main.world().kg.micro))
    _agent(monkeypatch, shows=[{"kind": "choice", "data": {"question": "Which?", "options": ["Mornings", "Evenings"]}},
                               {"kind": "lesson", "data": {"card": topic, "level": None}},
                               {"kind": "lesson", "data": {"card": "not_a_topic", "level": None}},
                               {"kind": "cards", "data": {"ids": [topic]}}])
    reply = client.post("/api/professor/turn", json={"student_id": _sid(client), "text": "when should I study?"}).json()
    assert reply["actions"] == [
        {"type": "ask", "label": "Mornings", "payload": {"text": "Mornings"}},
        {"type": "ask", "label": "Evenings", "payload": {"text": "Evenings"}},
        {"type": "practise", "label": reply["actions"][2]["label"], "payload": {"topic": topic}}]
    assert len(reply["detail"]["shows"]) == 4  # cards (and maps, modality cards) stay in detail: no web handler yet


def test_cutover_typed_go_ahead_approves_the_open_card(client, monkeypatch):
    """e2e step 7's "go ahead": answered in code against the newest open card, as the Professor does (6.4)."""
    import prototype.api.main as main

    w = main.world()
    sid = _sid(client)
    for p in main.proposals.open_for(w, sid):  # start from no open card
        main.proposals.decline(w, sid, p["id"])
    asked = []

    def agent(*args, **kwargs):
        asked.append(args[0].text)
        return TurnOut(turn_id="agent-turn", lane="main", offered=[], sentences=["Agent reply."])

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", agent)
    assert client.post("/api/professor/turn", json={"student_id": sid, "text": "go ahead"}).json()["source"] == "agent"
    assert asked == ["go ahead"]  # no card open: the agent answers

    before = w.profile(sid).goal_id
    to = next(g for g in w.kg.goals if g != before)
    _agent(monkeypatch, writes=[{"kind": "change", "status": "proposed", "student_id": sid, "change": "change_goal",
                                 "args": {"card": None, "minutes": None, "steps": None, "goal": to}, "why": "asked"}])
    pid = client.post("/api/professor/turn", json={"student_id": sid, "text": "switch my goal"}).json()["proposal"]["id"]
    monkeypatch.setattr(main, "run_turn", agent)
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "go ahead"}).json()
    assert reply["source"] == "rules" and reply["applied"]["proposal"] == pid, reply
    assert w.profile(sid).goal_id == to and asked == ["go ahead"]
    assert WEB_KEYS <= reply.keys()
