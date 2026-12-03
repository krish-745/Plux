"""The dock's effort switch (low / medium / high) and the Professor's thinking: the door streams the model's reasoning
next to its text, the turn sends it as `thinking` events before the sentences and keeps it with the reply, and no
thinking is shown while a practice question is open."""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

from prototype.api.modeldoor.door import _effort_override, effort_override
from prototype.api.tests.test_door import door_with, settings, store  # noqa: F401  (fixtures)
from prototype.api.tests.test_stream import _events, _sid


def chunk(text: str | None = None, reasoning: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text, reasoning_content=reasoning),
                                                    finish_reason=None)])


def test_the_door_streams_thinking_before_the_text_and_plain_iteration_stays_text_only(settings, store):  # noqa: F811
    pieces = [chunk(reasoning="Binary search halves "), chunk(reasoning="the range."), chunk("It halves "),
              chunk("the range each step.")]
    door, rec, _ = door_with(settings, store, pieces, list(pieces))
    with effort_override("medium"):
        evs = list(door.stream_messages(call_type="reply", messages=[{"role": "user", "content": "why?"}],
                                        use_cache=False).events())
    assert evs == [("thinking", "Binary search halves "), ("thinking", "the range."), ("text", "It halves "),
                   ("text", "the range each step.")]
    assert rec.calls[0]["reasoning_effort"] == "medium" and rec.calls[0]["max_tokens"] == 4000
    text = list(door.stream_messages(call_type="reply", messages=[{"role": "user", "content": "why?"}],
                                     use_cache=False))
    assert text == ["It halves ", "the range each step."]


def test_a_per_call_effort_still_beats_the_switch(settings, store):  # noqa: F811
    door, rec, _ = door_with(settings, store, [chunk("ok")])
    with effort_override("high"):
        list(door.stream_messages(call_type="route", messages=[{"role": "user", "content": "x"}], use_cache=False))
    assert rec.calls[0]["reasoning_effort"] == "low"  # routing keeps its cheap effort (LLM_EFFORT_BY_CALL)


class _Res:
    def __init__(self, effort):
        self.ok, self.error_kind, self.effort = True, None, effort


class _ThinkingStream:
    def __init__(self, seen):
        self.seen, self.result = seen, None

    def events(self):
        effort = _effort_override.get()
        self.seen.append(effort)
        try:
            yield ("thinking", "The student asks why the plan moved. ")
            yield ("thinking", "The facts name a check.")
            yield ("text", "Your plan moved after your last check. ")
            yield ("text", "That is the reason.")
        finally:
            self.result = _Res(effort)


class _ThinkingLLM:
    class ds:
        llm_fake = False

    def __init__(self):
        self.seen: list = []

    def stream(self, kind, msgs):
        return _ThinkingStream(self.seen)

    def messages(self, kind, msgs, **kw):  # the side-question path: one plain call, which here thinks about the answer
        return SimpleNamespace(ok=False, text="", error_kind="other", thinking="The answer is B.", effort="medium",
                               finish_reason=None), None

    def _count(self, *a):
        pass

    def note_fallback(self, *a):
        pass


def _turn(client, monkeypatch, body: dict):
    from prototype.api import professor

    llm = _ThinkingLLM()
    monkeypatch.setattr(professor, "get_llm", lambda: llm)
    r = client.post("/api/professor/turn/stream", json={"text": "why did my plan change?",
                                                       "client_turn_id": uuid.uuid4().hex, **body})
    assert r.status_code == 200
    return _events(r.content), llm


def test_the_turn_sends_thinking_before_the_sentences_at_the_effort_picked(client, monkeypatch):
    sid = _sid(41)
    evs, llm = _turn(client, monkeypatch, {"student_id": sid, "effort": "high"})
    kinds = [e for e, _ in evs]
    assert "thinking" in kinds and kinds.index("thinking") < kinds.index("sentence")
    assert [d["text"] for e, d in evs if e == "thinking"] == ["The student asks why the plan moved. ",
                                                              "The facts name a check."]
    assert llm.seen == ["high"]
    final = evs[-1][1]
    assert final["effort"] == "high"
    assert final["thinking"] == "The student asks why the plan moved. The facts name a check."
    stored = client.get(f"/api/students/{sid}/conversation").json()[-1]  # a reload shows it again
    reply = stored["reply"] if isinstance(stored["reply"], dict) else json.loads(stored["reply"])
    assert reply["thinking"] == final["thinking"] and reply["effort"] == "high"


def test_no_thinking_is_shown_while_a_practice_question_is_open(client, monkeypatch):
    from prototype.api import page

    monkeypatch.setattr(page, "_known_item", lambda item_id: True)
    evs, _ = _turn(client, monkeypatch, {"student_id": _sid(42), "effort": "medium",
                                         "page": {"screen": "practise", "item_id": "q:item-1"}})
    assert "thinking" not in [e for e, _ in evs]
    assert evs[-1][1]["intent"] != "error" and evs[-1][1]["thinking"] is None
    assert "The answer is B." not in json.dumps(evs)


def test_an_unknown_effort_is_refused(client):
    r = client.post("/api/professor/turn", json={"student_id": _sid(43), "text": "hi", "effort": "max"})
    assert r.status_code == 422


class _JsonLLM:
    """The side-question call: one JSON answer citing P1, made at high effort, with thinking the door collected."""

    class ds:
        llm_fake = False

    def json(self, kind, **kw):
        from prototype.api.modeldoor.door import _collected

        bucket = _collected.get()
        if bucket is not None:
            bucket.append(SimpleNamespace(thinking="P1 explains the latch.", effort="high"))
        return json.dumps({"answerable": True, "text": "A latch holds one bit [P1].", "cites": ["P1"]})

    def note_fallback(self, *a):
        pass


def test_a_side_answer_carries_its_thinking_except_on_a_practice_question(client, monkeypatch):
    from prototype.api import professor

    monkeypatch.setattr(professor, "get_llm", lambda: _JsonLLM())
    cs = {"programme": "cs", "goal_id": None}
    r = professor.side_answer(cs, "flip flop latch clock")
    assert r["source"] == "llm" and r["thinking"] == "P1 explains the latch." and r["effort"] == "high"
    assert professor.side_answer(cs, "flip flop latch clock", practise=True)["thinking"] is None
