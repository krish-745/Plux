"""LLM v2 step 2 (llm_v2_a §2 "Deadlines", 04c §1): one clock per turn. The first piece of any model call within
8 s, the whole turn within 12 s, no new tool round after 7 s, at Low effort; Medium 30 s and High 60 s a turn
(decided 2026-12-01). On a timeout the student gets the code-led reply and a Try again button."""

from __future__ import annotations

import uuid
from dataclasses import replace

from prototype.api.modeldoor.door import Deadline, effort_override, turn_deadline
from prototype.api.tests.test_door import RateLimitError, door_with, response, settings, store  # noqa: F401
from prototype.api.tests.test_thinking import chunk

MSGS = [{"role": "user", "content": "why?"}]


# ---------------- the clock ----------------

def test_the_clock_follows_the_effort(settings):  # noqa: F811
    with turn_deadline(settings) as dl:
        assert (dl.turn_s, dl.first_chunk_s, dl.round_cutoff_s) == (12, 8, 7)  # LLM_REASONING_EFFORT=low
    with effort_override("medium"), turn_deadline(settings) as dl:
        assert dl.turn_s == 30
    with effort_override("high"), turn_deadline(settings) as dl:
        assert dl.turn_s == 60


def test_no_new_round_after_the_cutoff():
    dl = Deadline(turn_s=12, first_chunk_s=8, round_cutoff_s=7)
    assert dl.may_start_round()
    dl.started -= 7.5
    assert not dl.may_start_round() and not dl.expired()
    dl.started -= 5
    assert dl.expired()


# ---------------- the door under a clock ----------------

def test_a_call_inside_a_turn_waits_at_most_the_first_chunk_limit(settings, store):  # noqa: F811
    door, rec, _ = door_with(settings, store, response("ok"), response("ok"))
    door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
    assert rec.calls[0]["timeout"] == 20  # outside a turn: unchanged
    with turn_deadline(settings):
        door.complete_text(call_type="reply", system="s", user="u2", use_cache=False)
    assert rec.calls[1]["timeout"] == 8


def test_a_call_never_waits_past_the_turn(settings, store):  # noqa: F811
    door, rec, _ = door_with(settings, store, response("ok"))
    with turn_deadline(settings) as dl:
        dl.started -= 9  # 3 s left
        door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
    assert 2.5 <= rec.calls[0]["timeout"] <= 3.0


def test_no_call_starts_once_the_turn_is_over(settings, store):  # noqa: F811
    door, rec, _ = door_with(settings, store, response("ok"))
    with turn_deadline(settings) as dl:
        dl.started -= 13
        r = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
        tr, calls = door.complete_tools(call_type="turn", messages=MSGS, tools=[], use_cache=False)
        cs = door.stream_messages(call_type="reply", messages=MSGS, use_cache=False)
        assert list(cs) == []
    assert rec.calls == []
    assert not r.ok and r.error_kind == "timeout"
    assert not tr.ok and tr.error_kind == "timeout" and calls == []
    assert not cs.result.ok and cs.result.error_kind == "timeout"


def test_a_retry_that_does_not_fit_is_skipped(settings, store):  # noqa: F811
    door, rec, sleeps = door_with(settings, store, RateLimitError("3"), response("ok"))
    with turn_deadline(settings) as dl:
        dl.started -= 10  # 2 s left; the provider asks for 3
        r = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
    assert not r.ok and len(rec.calls) == 1 and sleeps == []


def test_a_stream_that_runs_past_the_turn_stops_and_keeps_what_arrived(settings, store):  # noqa: F811
    holder = {}

    def pieces():
        yield chunk("First part. ")
        holder["dl"].started -= 13  # the turn runs out while the reply is still coming
        yield chunk("Second ")
        yield chunk("never read.")

    door, rec, _ = door_with(settings, store, pieces())
    with turn_deadline(settings) as dl:
        holder["dl"] = dl
        cs = door.stream_messages(call_type="reply", messages=MSGS, use_cache=False)
        got = list(cs)
    # the reader thread may run ahead of the clock check, so "Second " may or may not have been read in time
    assert got[0] == "First part. " and "never read." not in got
    assert cs.result.ok and cs.result.finish_reason == "deadline" and cs.result.text == "".join(got)


# ---------------- a whole turn ----------------

class _Res:
    def __init__(self, ok=True, finish="stop", error_kind=None):
        self.ok, self.finish_reason, self.error_kind, self.effort = ok, finish, error_kind, "low"


class _Stream:
    def __init__(self, pieces, res):
        self.pieces, self._res, self.result = pieces, res, None

    def events(self):
        try:
            for p in self.pieces:
                yield ("text", p)
        finally:
            self.result = self._res


class _LLM:
    class ds:
        llm_fake = False

    def __init__(self, pieces, res):
        self.pieces, self.res = pieces, res

    def stream(self, kind, msgs):
        return _Stream(self.pieces, self.res)

    def note_fallback(self, *a):
        pass


def _turn(client, monkeypatch, llm, text="why did my plan change?"):
    from prototype.api import professor
    from prototype.api.tests.test_stream import _events, _sid

    monkeypatch.setattr(professor, "get_llm", lambda: llm)
    r = client.post("/api/professor/turn/stream", json={"student_id": _sid(42), "text": text,
                                                       "client_turn_id": uuid.uuid4().hex})
    return _events(r.content)


def test_a_reply_cut_by_the_clock_shows_only_whole_sentences(client, monkeypatch):
    evs = _turn(client, monkeypatch, _LLM(["Your plan moved. ", "It moved because"], _Res(finish="deadline")))
    sentences = [d["text"] for e, d in evs if e == "sentence"]
    assert sentences == ["Your plan moved."]
    assert evs[-1][1]["text"] == "Your plan moved." and evs[-1][1]["source"] == "llm"


def test_a_timeout_gives_the_code_led_reply_and_a_try_again_button(client, monkeypatch):
    text = "why did my plan change?"
    evs = _turn(client, monkeypatch, _LLM([], _Res(ok=False, finish=None, error_kind="timeout")), text)
    final = evs[-1][1]
    assert final["source"] == "template" and [e for e, _ in evs if e == "sentence"]
    retry = [a for a in final["actions"] if a.get("type") == "ask"]
    assert retry and retry[0]["payload"]["text"] == text


def test_the_stream_route_runs_the_turn_on_a_clock(client, monkeypatch):
    from prototype.api.modeldoor import door

    seen = {}

    class _Spy(_LLM):
        def stream(self, kind, msgs):
            seen["dl"] = door.current_deadline()
            return super().stream(kind, msgs)

    _turn(client, monkeypatch, _Spy(["Fine. "], _Res()))
    assert seen["dl"] is not None and seen["dl"].turn_s == 12


def test_settings_carry_the_limits_as_env_vars(monkeypatch):
    from prototype.api.config import get_door_settings

    monkeypatch.setenv("TURN_DEADLINE_BY_EFFORT", "low=10,medium=20,high=40")
    s = get_door_settings()
    assert s.turn_deadline_by_effort["low"] == 10 and s.first_chunk_by_effort["low"] == 8
    assert replace(s, round_cutoff_by_effort={"low": 5}).round_cutoff_by_effort["low"] == 5


def test_the_tool_loop_starts_no_round_after_the_cutoff(client, monkeypatch):
    from prototype.api import professor
    from prototype.api.modeldoor import door
    from prototype.api.tests.test_part4_changes import _LoopLLM, _sid

    class _Slow(_LoopLLM):
        def complete_tools(self, **kw):
            door.current_deadline().started -= 7.5  # the first round took past the 7 s cutoff
            return super().complete_tools(**kw)

    stub = _Slow()
    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    text = "if I drop a course can I still graduate on time?"
    r = client.post("/api/professor/turn", json={"student_id": _sid(87), "text": text}).json()
    assert stub.tool_rounds == 1 and stub.text_calls == 0
    assert r["source"] == "template"
    assert any(a.get("type") == "ask" and a["payload"]["text"] == text for a in r["actions"])


# ---------------- a hard wall clock, whatever the network does (2026-12-01: an 18 s route call on a slow link) ----

def _tight(settings, first=0.3, turn=1.0):  # noqa: F811
    return replace(settings, first_chunk_by_effort={"low": first}, turn_deadline_by_effort={"low": turn},
                   round_cutoff_by_effort={"low": turn})


def test_a_call_that_hangs_past_its_limit_is_cut_on_the_clock(settings, store):  # noqa: F811
    import time as _t

    def slow(**kw):
        _t.sleep(1.5)  # a provider that ignores the timeout it was given
        return response("late")

    door, _, _ = door_with(settings, store)
    door._completion = slow
    t0 = _t.monotonic()
    with turn_deadline(_tight(settings)):
        r = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
        tr, calls = door.complete_tools(call_type="turn", messages=MSGS, tools=[], use_cache=False)
    assert _t.monotonic() - t0 < 1.4  # both calls gave up on the clock, well before the sleeps ended
    assert not r.ok and r.error_kind == "timeout" and not tr.ok and tr.error_kind == "timeout"


def test_a_stream_whose_first_piece_never_comes_is_cut_on_the_clock(settings, store):  # noqa: F811
    import time as _t

    def stalls():
        _t.sleep(1.5)
        yield chunk("late")

    door, _, _ = door_with(settings, store, stalls())
    t0 = _t.monotonic()
    with turn_deadline(_tight(settings)):
        cs = door.stream_messages(call_type="reply", messages=MSGS, use_cache=False)
        got = list(cs)
    assert _t.monotonic() - t0 < 1.0 and got == []
    assert not cs.result.ok and cs.result.error_kind == "timeout"


def test_a_stream_that_stalls_mid_reply_keeps_what_arrived(settings, store):  # noqa: F811
    import time as _t

    def stalls():
        yield chunk("First part. ")
        _t.sleep(2.0)
        yield chunk("never read.")

    door, _, _ = door_with(settings, store, stalls())
    t0 = _t.monotonic()
    with turn_deadline(_tight(settings, first=0.5, turn=0.8)):
        cs = door.stream_messages(call_type="reply", messages=MSGS, use_cache=False)
        got = list(cs)
    assert _t.monotonic() - t0 < 1.5 and got == ["First part. "]
    assert cs.result.ok and cs.result.finish_reason == "deadline"
