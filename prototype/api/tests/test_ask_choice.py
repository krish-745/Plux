"""LLM v2 step 6 (PROF-05, 04c §3 tool 10): one clarifying question. The model may call ask_choice once per turn with
2 to 4 short options; the reply is the question with one tap-to-send chip per option, and the turn ends there. Vague
typed messages (intent unclear) reach the model so it can ask (decided 2026-12-01); the fixed chips stay as the
fallback, and spoken turns keep the fixed line."""

from __future__ import annotations

from prototype.api.tests.test_no_half_turns import _clear, _Res, _ScriptLLM, _sid, _w

CHOICE = {"question": "Which part should get lighter?",
          "options": ["10-minute sessions", "Fewer topics this week", "Move the hardest topic later"]}


def test_ask_choice_is_offered_on_every_turn_even_an_untrusted_one():
    from prototype.api import tools

    for speech in (False, True):
        for untrusted in (False, True):
            names = {d["function"]["name"] for d in tools.openai_tools(speech=speech, untrusted=untrusted)}
            assert "ask_choice" in names


def test_ask_choice_checks_its_options_and_allows_one_per_turn(client):
    from prototype.api import tools

    ctx = tools.Ctx(w=_w(), sid=_sid(199))
    assert "error" in tools.run(ctx, "ask_choice", {"question": "Which?", "options": ["only one"]})
    assert "error" in tools.run(ctx, "ask_choice", {"question": "Which?", "options": ["a", "b", "c", "d", "e"]})
    assert "error" in tools.run(ctx, "ask_choice", {"question": "Which?", "options": ["same", "Same"]})
    ok = tools.run(ctx, "ask_choice", CHOICE)
    assert ok == {"asked": True} and ctx.ended and ctx.choice["options"] == CHOICE["options"]
    again = tools.run(ctx, "ask_choice", CHOICE)
    assert again["error"] == "refused" and "one question" in again["detail"]


def _turn(client, monkeypatch, stub, text, **body):
    from prototype.api import professor

    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    return client.post("/api/professor/turn", json={"student_id": _sid(200), "text": text, **body}).json()


def test_a_vague_request_gets_one_question_with_a_chip_per_option(client, monkeypatch):
    _clear(_sid(200))
    r = _turn(client, monkeypatch, _ScriptLLM([("ask_choice", CHOICE)]), "make this lighter")
    assert r["text"] == CHOICE["question"] and r["source"] == "llm"
    chips = [a for a in r["actions"] if a["type"] == "ask"]
    assert [a["label"] for a in chips] == CHOICE["options"]
    assert [a["payload"]["text"] for a in chips] == CHOICE["options"]


def test_an_unclear_typed_message_reaches_the_model(client, monkeypatch):
    from prototype.api import professor

    monkeypatch.setattr(professor, "route", lambda t: setattr(t, "intent", "unclear") or
                        setattr(t, "route_source", "llm"))
    r = _turn(client, monkeypatch, _ScriptLLM([("ask_choice", CHOICE)]), "hmm the thing")
    assert r["text"] == CHOICE["question"]


def test_an_unclear_message_keeps_the_fixed_chips_when_the_model_fails(client, monkeypatch):
    from prototype.api import professor

    monkeypatch.setattr(professor, "route", lambda t: setattr(t, "intent", "unclear") or
                        setattr(t, "route_source", "llm"))
    r = _turn(client, monkeypatch, _ScriptLLM("fail"), "hmm the thing")
    assert r["text"] == professor.UNCLEAR_TEXT
    assert [a["label"] for a in r["actions"] if a["type"] == "ask"] == [c["label"] for c in professor.ASK_CHIPS]


def test_a_spoken_unclear_turn_keeps_the_fixed_line(client, monkeypatch):
    from prototype.api import professor

    calls = []

    class _Spy(_ScriptLLM):
        def complete_tools(self, **kw):
            calls.append(1)
            return super().complete_tools(**kw)

    monkeypatch.setattr(professor, "route", lambda t: setattr(t, "intent", "unclear") or
                        setattr(t, "route_source", "llm"))
    r = _turn(client, monkeypatch, _Spy([("ask_choice", CHOICE)]), "hmm the thing", modality="speech")
    assert r["text"].startswith(professor.UNCLEAR_TEXT[:20]) and calls == []


def test_a_question_that_fails_the_sentence_check_falls_back(client, monkeypatch):
    bad = {"question": "Should we move CSX99 to week 7?", "options": ["Yes", "No"]}  # a code no record has
    r = _turn(client, monkeypatch, _ScriptLLM([("ask_choice", bad)]), "make this lighter")
    assert "CSX99" not in r["text"] and not [a for a in r["actions"] if a.get("label") == "Yes"]


_ = _Res  # shared stub types, imported for the scripted model
