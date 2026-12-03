"""The router (2026-11-30): a question about the student's own plan is never sent to the lecture notes, a guess never
turns into an action, and messy speech reaches the model instead of a broad regex. evals/routing scores the whole set."""

from __future__ import annotations

import json

from prototype.api import professor as P


class _Router:
    """A stand-in model door for route(): replies with `out`, or raises when `out` is an exception."""

    def __init__(self, out):
        self.out, self.calls, self.fallbacks = out, [], []

    def json(self, kind, *, system, user, schema, name, model=None):
        self.calls.append(json.loads(user))
        if isinstance(self.out, Exception):
            raise self.out
        return json.dumps(self.out)

    def note_fallback(self, kind, why):
        self.fallbacks.append((kind, why))


def _turn(text: str, modality: str = "text") -> P.Turn:
    return P.Turn(sid="S026", session="s", text=text, modality=modality)


def _route(monkeypatch, text: str, out=None, modality: str = "text") -> tuple[P.Turn, _Router | None]:
    door = _Router(out) if out is not None else None
    monkeypatch.setattr(P, "get_llm", lambda: door)
    monkeypatch.setattr(P, "recent_turns", lambda sid, n=6: [])
    t = _turn(text, modality)
    P.route(t)
    return t, door


def test_a_plan_question_is_show_plan_not_a_notes_question(monkeypatch):
    for text in ("what is my plan this week", "so i am thinking to what is my plan? week", "aaj ka plan kya hai"):
        t, _ = _route(monkeypatch, text, modality="speech")
        assert t.intent == "show_plan", text


def test_a_topic_question_still_goes_to_the_notes(monkeypatch):
    t, _ = _route(monkeypatch, "what is a cache")
    assert t.intent == "explain_topic" and t.route_source == "rules"


def test_a_router_error_is_unclear_not_what_next(monkeypatch):
    t, door = _route(monkeypatch, "this is the output from the tool after I ran it", RuntimeError("down"),
                     modality="speech")
    assert t.intent == "unclear" and t.route_source == "default"
    assert door.fallbacks == [("route", "RuntimeError")]


def test_a_low_confidence_route_is_unclear_and_logged(monkeypatch):
    t, door = _route(monkeypatch, "this is the output from the tool after I ran it",
                     {"intent": "off_topic", "topic": "", "confidence": 0.35}, modality="speech")
    assert t.intent == "unclear" and door.fallbacks == [("route", "low_confidence:off_topic")]


def test_speech_goes_to_the_model_even_when_a_broad_rule_matches(monkeypatch):
    t, door = _route(monkeypatch, "hello what are you doing here",
                     {"intent": "smalltalk", "topic": "", "confidence": 0.9}, modality="speech")
    assert t.route_source == "llm" and door.calls and door.calls[0]["spoken"] is True


def test_a_short_typed_question_skips_the_model(monkeypatch):
    t, door = _route(monkeypatch, "what should I do next", {"intent": "unclear", "topic": "", "confidence": 0.9})
    assert t.intent == "what_next" and door.calls == []


def test_a_long_messy_typed_message_goes_to_the_model(monkeypatch):
    t, door = _route(monkeypatch, "ok so what is going on. like how does it all fit together with my courses?",
                     {"intent": "show_plan", "topic": "", "confidence": 0.8})
    assert t.intent == "show_plan" and t.route_source == "llm"


def test_unclear_reply_offers_chips_and_never_moves(client):
    r = client.post("/api/professor/turn", json={"student_id": "S026", "text": "Actually,", "modality": "speech"}).json()
    assert r["intent"] == "unclear" and r["auto_ok"] is False
    assert [a["type"] for a in r["actions"]] == ["ask", "ask"]


def test_show_plan_names_the_weeks_topics(client):
    r = client.post("/api/professor/turn", json={"student_id": "S026", "text": "What's my plan this week?"}).json()
    assert r["intent"] == "show_plan" and "no notes" not in r["text"].lower()
    assert any(a.get("target") == "plan?tab=week" for a in r["actions"])
