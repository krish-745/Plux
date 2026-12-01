"""Part 5 v3 §5.5 to §5.7: the grammar (T1), read-backs (T3), voice never auto-applies (T12), and the confirmation
step through real speech turns (the core of T2; evals/voice runs all 14 scenarios)."""

from __future__ import annotations

import pytest

from prototype.api import control, db, planlog, proposals
from prototype.api.voice import grammar


@pytest.mark.parametrize("text,pending,playing,expected", [
    ("confirm", True, False, "confirm"),
    ("Yes, confirm.", True, False, "confirm"),
    ("haan confirm", True, False, "confirm"),
    ("pakka", True, False, "confirm"),
    ("yes", True, False, "yes"),
    ("okay", True, False, "yes"),
    ("theek hai", True, False, "yes"),
    ("hun", True, False, "yes"),  # Moonshine's "haan"
    ("cancel", True, False, "cancel"),
    ("nahin", True, False, "cancel"),
    ("stop", True, False, "cancel"),
    ("stop", False, True, "stop_talking"),
    ("chup", False, True, "stop_talking"),
    ("undo", False, False, "undo"),
    ("wapas karo", False, False, "undo"),
    ("umm undo that please", False, False, "undo"),
    ("say that again", True, False, "repeat"),
    ("what's pending?", False, False, "pending"),
    ("not this one", False, False, "decline"),
    ("later", False, False, "later"),
    ("stop these", False, False, "stop_nudges"),
    ("by the way what is a heap", False, False, "aside"),
    # 2026-11-30: allow / proceed and their negatives, English and Hinglish
    ("allow", True, False, "yes"),  # a plain yes: a plan change still needs "confirm" after the read-back
    ("Proceed.", True, False, "yes"),
    ("haan kar do", True, False, "yes"),
    ("don't allow", True, False, "cancel"),
    ("do not proceed", True, False, "cancel"),
    ("mat karo", True, False, "cancel"),
    ("rehne do", True, False, "cancel"),
    ("allow", False, False, "approve"),  # nothing pending: asks to approve the change on screen
    ("approve it", False, False, "approve"),
    ("don't allow", False, False, "decline"),
    ("don't proceed", False, False, "decline"),
])
def test_grammar_matches_each_command(text, pending, playing, expected):
    assert grammar.match(text, pending=pending, playing=playing).command == expected


@pytest.mark.parametrize("text,expected", [
    ("open it", "open"), ("yes", "open"), ("haan", "open"), ("kholo", "open"), ("show me", "open"),
    ("stay here", "stay"), ("no", "stay"), ("not now", "stay"), ("nahi", "stay"), ("yahin raho", "stay"),
    ("allow", "approve"),  # "allow" is about a plan change, never a screen move
    ("what is a heap", "none"),
    # 2026-11-30, from a real chat: a yes-word, then an open verb, then anything about the card itself
    ("Yeah, open.", "open"), ("yeah open it", "open"), ("ok open it", "open"), ("haan open karo", "open"),
    ("Yeah, open. I want to see what's in this week", "open"), ("yes please show me", "open"),
    ("no, stay here", "stay"), ("no don't open it", "stay"),
    ("yeah open what you know", "none"),  # names another page: copilot.resolve takes it there
    ("yes but what about CSX07", "none"),
])
def test_a_waiting_suggestion_card_takes_open_or_stay(text, expected):
    assert grammar.match(text, suggestion=True).command == expected


@pytest.mark.parametrize("text,pending", [
    ("confirmed it yesterday", True),  # near-misses never match (T1)
    ("no idea what that means", True),
    ("yes but what about CSX07", True),
    ("undo my whole degree", False),
    ("yes", False),  # nothing pending, nothing playing: ordinary text for the router
    ("no", False),
    ("stop", False),
    ("how do I proceed with graphs", False),  # "proceed" only counts as the whole utterance
    ("allow me to ask about trees", False),
    ("change my plan", False),  # a request: the model turns it into a Change card
])
def test_near_misses_go_to_the_router(text, pending):
    assert grammar.match(text, pending=pending).command == "none"


@pytest.mark.parametrize("text,reason", [
    ("I don't have the time", "not_enough_time"), ("not my goal right now", "not_my_goal"),
    ("I'd rather choose myself", "rather_choose"), ("something else", "something_else"),
])
def test_decline_reasons_by_keyword(text, reason):
    assert grammar.reason_of(text) == reason


DELTA = {"added_courses": [], "removed_courses": ["CSX06"], "moved_courses": [], "inserted_micro_bundles": [],
         "pruned_micro_bundles": [], "mus_conflicts": [], "options_withdrawn": [], "coverage": None,
         "standing": None, "other_changes": []}


@pytest.mark.parametrize("field,value,words", [
    ("moved_courses", [{"course": "MA204"}], "MA204"),
    ("options_withdrawn", ["t"], "a choice you had would go"),
    ("coverage", {"level": "x"}, "how much of your goal fits"),
    ("standing", {"band": "x"}, "your standing changes"),
    ("inserted_micro_bundles", [{}, {}, {}, {}], "4 steps in your week change"),
    ("mus_conflicts", ["x"], "not every request fits"),
    ("other_changes", ["programme"], "I can't fully preview it"),
])
def test_the_readback_names_every_rule_that_fired(field, value, words):
    found = control.surprises("reject_course", {"code": "CSX06"}, {**DELTA, field: value})
    assert words.lower() in control.surprise_words("reject_course", {"code": "CSX06"}, found).lower()


def test_speech_never_auto_applies_cases_3_and_6(monkeypatch):
    monkeypatch.setenv("CONTROL_CHAT_APPLY_UNDO", "1")  # even with case 6 switched on for typing
    clean = {**DELTA, "removed_courses": []}
    assert control.decide("set_hours", "student_ui", "", {"hours_per_week": 6}, None, modality="speech")[0] == "ask"
    assert control.decide("set_hours", "student_request", "set my hours to 6", {"hours_per_week": 6},
                          {"valid": True, "delta": clean}, modality="speech")[0] == "ask"
    assert control.decide("set_hours", "student_request", "set my hours to 6", {"hours_per_week": 6},
                          {"valid": True, "delta": clean})[0] == "apply_undo"


# ---------------- through speech turns ----------------

def _sid(i: int) -> str:
    from prototype.api.engine import world

    ids = list(world().student_ids)
    return ids[i % len(ids)]


def _say(client, sid, text, **voice):
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": text, "modality": "speech",
                                                 "voice": voice or None})
    assert r.status_code == 200, r.text
    return r.json()


def _reset(sid):
    with db.cursor() as cur:
        cur.execute("UPDATE p1_voice_pending SET status='cancelled' WHERE student_id=%s AND status='pending'", (sid,))
        cur.execute("UPDATE p1_proposals SET status='stale' WHERE student_id=%s AND status='proposed'", (sid,))


def test_an_hours_change_by_voice_reads_back_and_applies_only_on_confirm(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(93)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    new = 8 if h != 8 else 9
    r = _say(client, sid, f"set my hours to {new}")
    assert r["voice"]["status"] == "pending" and "To confirm" in r["text"] and r["voice"]["strict"]
    assert w.profile(sid).weekly_hours_available == h  # nothing applied yet
    plain = _say(client, sid, "yes")
    assert plain["voice"]["status"] == "need_confirm" and w.profile(sid).weekly_hours_available == h
    done = _say(client, sid, "confirm")
    assert done["voice"]["status"] == "confirmed" and w.profile(sid).weekly_hours_available == new
    pid = int(r["proposal"]["id"])
    assert proposals.get(pid)["decided_via"] == "voice"
    v = proposals.get(pid)["applied_version"]
    assert planlog.meta(sid)[v]["via"] == "voice"


def test_allow_reads_back_and_only_confirm_applies(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(92)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    p = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 2}, origin="professor", reason="more practice")
    _say(client, sid, "what's pending?")
    r = _say(client, sid, "allow")
    assert r["voice"]["status"] == "pending" and r["voice"]["strict"] and w.profile(sid).weekly_hours_available == h
    again = _say(client, sid, "proceed")  # a plain yes is not enough for a plan change
    assert again["voice"]["status"] == "need_confirm" and w.profile(sid).weekly_hours_available == h
    done = _say(client, sid, "confirm")
    assert done["voice"]["status"] == "confirmed" and proposals.get(p["id"])["status"] == "applied"


def test_dont_allow_on_a_read_back_changes_nothing(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(91)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    p = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 1}, origin="professor", reason="more practice")
    _say(client, sid, "what's pending?")
    _say(client, sid, "allow")
    c = _say(client, sid, "don't allow")
    assert c["voice"]["status"] == "cancelled" and proposals.get(p["id"])["status"] == "proposed"


@pytest.mark.parametrize("text,choice", [("open it", "open"), ("stay here", "stay")])
def test_a_suggestion_card_by_voice(client, text, choice):
    sid = _sid(90)
    _reset(sid)
    r = _say(client, sid, text, suggestion={"type": "open", "label": "See plan history"})
    assert r["voice"]["status"] == "suggestion" and r["voice"]["choice"] == choice


def test_cancel_leaves_it_proposed_and_other_speech_cancels(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(94)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    r = _say(client, sid, f"set my hours to {int(h) + 1}")
    pid = int(r["proposal"]["id"])
    c = _say(client, sid, "cancel")
    assert c["voice"]["status"] == "cancelled" and proposals.get(pid)["status"] == "proposed"
    _say(client, sid, f"set my hours to {int(h) + 2}")
    _say(client, sid, "what should I do next?")  # anything else: cancelled as other_speech, handled as a turn
    with db.cursor() as cur:
        cur.execute("SELECT reason FROM p1_voice_pending WHERE student_id=%s ORDER BY id DESC LIMIT 1", (sid,))
        assert cur.fetchone()["reason"] == "other_speech"


def test_an_overlapped_confirm_is_refused_and_read_again(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(95)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    _say(client, sid, f"set my hours to {int(h) + 1}")
    r = _say(client, sid, "confirm", overlapped_playback=True)
    assert r["voice"]["status"] == "repeat" and w.profile(sid).weekly_hours_available == h


def test_a_tier_3_approve_by_voice_makes_no_pending_row_and_focuses_the_card(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(96)
    _reset(sid)
    other = next(g for g in w.kg.goals.values() if g.id != w.profile(sid).goal_id)
    r = _say(client, sid, f"switch my goal to {other.name}")
    assert r["voice"].get("focus") and "yours to decide" in r["text"]
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_voice_pending WHERE student_id=%s AND status='pending'", (sid,))
        assert cur.fetchone()["n"] == 0


def test_whats_pending_lists_then_decline_by_voice_writes_the_memory(client):
    from prototype.api import memory_store
    from prototype.api.engine import world

    w = world()
    sid = _sid(97)
    _reset(sid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
    p = proposals.create(w, sid, "set_hours", {"hours_per_week": w.profile(sid).weekly_hours_available + 3},
                         origin="professor", reason="more time for the hard topics")
    lst = _say(client, sid, "what's pending?")
    assert lst["voice"]["items"][0]["id"] == str(p["id"])
    d = _say(client, sid, "not this one")
    assert d["voice"]["status"] == "pending" and not d["voice"]["strict"]
    assert _say(client, sid, "yes")["voice"]["status"] == "reason"
    done = _say(client, sid, "I don't have the time")
    assert done["voice"]["status"] == "confirmed" and proposals.get(p["id"])["status"] == "declined"
    assert [m for m in memory_store.rows(sid) if m["name"].startswith("declined-")]


def test_request_decision_refuses_an_item_not_on_screen_and_untrusted_turns(client):
    from prototype.api import tools
    from prototype.api.engine import world

    w = world()
    sid = _sid(98)
    _reset(sid)
    p = proposals.create(w, sid, "set_hours", {"hours_per_week": 3}, origin="professor", reason="x")
    ctx = tools.Ctx(w=w, sid=sid, thread=None, modality="speech")
    out = tools.run(ctx, "request_decision", {"target_kind": "proposal", "target_id": str(p["id"]),
                                              "decision": "approve"})
    assert out.get("say_tpl") == "voice.not_on_screen"
    ctx = tools.Ctx(w=w, sid=sid, untrusted=True, modality="speech")
    assert "pasted" in tools.run(ctx, "request_decision", {"target_kind": "proposal", "target_id": "1",
                                                            "decision": "approve"})["detail"]
    text_ctx = tools.Ctx(w=w, sid=sid)
    assert "no tool called" in tools.run(text_ctx, "list_open", {})["detail"]  # voice tools are speech-only


def test_the_tap_path_confirms_a_pending_row(client):
    from prototype.api.engine import world

    w = world()
    sid = _sid(99)
    _reset(sid)
    h = w.profile(sid).weekly_hours_available
    r = _say(client, sid, f"set my hours to {int(h) + 1}")
    pid = r["voice"]["pending_id"]
    out = client.post(f"/api/students/{sid}/voice/pending/{pid}/confirm").json()
    assert out["status"] == "confirmed" and w.profile(sid).weekly_hours_available == int(h) + 1
