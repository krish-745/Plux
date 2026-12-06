"""PRD v2 §3.4 on POST /api/plux/turn: a voiced turn gets a reflex line first (R-101) and one stored, resolvable
`say` ref per reply sentence; voice off or off the record speaks nothing. Fake model, no database (spoken.put is
stubbed with a dict)."""
from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.plux import router as plux_router
from prototype.api.speech import lines, spoken


def _events(r) -> list[dict]:
    return [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]


def _client(monkeypatch) -> tuple[TestClient, dict]:
    monkeypatch.setenv("LLM_FAKE", "1")
    for k in ("LLM_API_KEY", "OPENROUTER_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    store: dict = {}

    def put(ref, sid, say, lang=None):
        store[ref] = (sid, say)
        return ref

    monkeypatch.setattr(spoken, "put", put)
    app = FastAPI()
    app.include_router(plux_router.router)
    return TestClient(app), store


def _turn(c, **kw):
    body = {"student_id": "S001", "text": "what should I do next", "page": {"screen": "talk"}, **kw}
    return _events(c.post("/api/plux/turn", json=body))


def test_a_spoken_turn_gets_the_reflex_first_then_a_ref_per_sentence(monkeypatch):
    c, store = _client(monkeypatch)
    ev = _turn(c, mode="ptt", voice=True)
    kinds = [e["type"] for e in ev]
    assert kinds[0] == "status" and kinds[1] == "reflex" and kinds[-1] == "done"
    assert ev[1]["ref"].startswith("tpl:reflex.") and ev[1]["ref"][4:] in lines.LINES
    says = [e for e in ev if e["type"] == "say"]
    assert says, "a voiced reply carries say events"
    for s in says:
        assert s["ref"].startswith("turn:p") and store[s["ref"]] == ("S001", s["say"])
    # the spoken words are the shown words, never more (§5.3)
    shown = "".join(e["delta"] for e in ev if e["type"] == "text")
    assert all(s["say"].split()[0] in shown for s in says)


def test_voice_off_speaks_nothing(monkeypatch):
    c, store = _client(monkeypatch)
    ev = _turn(c, mode="ptt")
    assert not [e for e in ev if e["type"] in ("say", "reflex")] and not store


def test_off_the_record_is_captions_only(monkeypatch):
    c, store = _client(monkeypatch)
    ev = _turn(c, mode="ptt", voice=True, off_record=True)
    assert not [e for e in ev if e["type"] in ("say", "reflex")] and not store


def test_a_typed_turn_with_voice_on_is_spoken_but_has_no_reflex(monkeypatch):
    c, _ = _client(monkeypatch)
    ev = _turn(c, voice=True)
    assert not [e for e in ev if e["type"] == "reflex"] and [e for e in ev if e["type"] == "say"]


def test_a_failed_store_leaves_captions(monkeypatch):
    c, _ = _client(monkeypatch)

    def down(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(spoken, "put", down)
    ev = _turn(c, mode="ptt", voice=True)
    assert ev[-1]["type"] == "done" and any(e["type"] == "text" for e in ev)
    assert not [e for e in ev if e["type"] == "say"]


def test_the_reflex_is_stable_for_one_question():
    assert plux_router.reflex_ref("hello") == plux_router.reflex_ref("hello")
    assert all(k in lines.LINES for k in plux_router.REFLEX_KEYS)


def test_plux_has_no_tool_that_approves_a_plan_change():
    """R-103: a spoken yes can't approve a change because the agent can only propose one; approving is a tap."""
    from prototype.api.plux import tools
    src = open(tools.__file__).read()
    assert "propose_change" in src
    assert not any(n in src for n in ('"approve_change"', '"apply_change"', '"accept_change"'))
