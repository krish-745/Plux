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
    """R-103: a spoken yes can't approve a change because the agent's only plan tool proposes one; approving is the
    card's tap. Reads the real tool registry, so a new approve-like tool fails this."""
    from prototype.api.plux import tools
    names = {t["function"]["name"] for t in tools.TOOLS}
    assert "propose_change" in names
    assert not [n for n in names if any(w in n for w in ("approve", "apply", "accept", "confirm"))]


def test_a_voiced_turn_with_the_agent_tools_on_still_speaks(monkeypatch):
    c, _ = _client(monkeypatch)
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    ev = _turn(c, mode="ptt", voice=True)
    assert ev[1]["type"] == "reflex" and ev[-1]["type"] == "done"
    if any(e["type"] == "text" for e in ev):
        assert [e for e in ev if e["type"] == "say"]


def test_heard_route_trims_through_the_store(monkeypatch):
    from prototype.api.plux import chat_store
    c, _ = _client(monkeypatch)
    got = {}
    monkeypatch.setattr(chat_store, "cut_to_heard", lambda sid, tid, upto: got.update(a=(sid, tid, upto)) or True)
    r = c.post("/api/plux/heard", json={"student_id": "S001", "turn_id": "abc", "upto": 1})
    assert r.json() == {"stored": True} and got["a"] == ("S001", "abc", 1)


class _Cur:
    """Just enough of a cursor for cut_to_heard: p1_spoken rows in, the p1_turns update out."""
    def __init__(self, spoken_rows, log):
        self.rows, self.log, self.rowcount, self._out = spoken_rows, log, 0, []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, args):
        if sql.startswith("SELECT"):
            sid, refs = args
            self._out = [{"ref": r, "say": s} for r, s in self.rows if r in refs]
        else:
            self.log.append(args)
            self.rowcount = 1

    def fetchall(self):
        return self._out


def test_cut_to_heard_keeps_only_the_lines_played_in_order(monkeypatch):
    from prototype.api import db
    from prototype.api.plux import chat_store
    log: list = []
    rows = [("turn:pT1:2", "Second line."), ("turn:pT1:1", "First line."), ("turn:pT1:3", "Third line.")]
    monkeypatch.setattr(db, "cursor", lambda: _Cur(rows, log))
    assert chat_store.cut_to_heard("S001", "T1", 2) is True
    text, _tokens, reply, sid, tid = log[0]
    assert text == "First line. Second line. [cut off]" and "Third" not in text
    assert json.loads(reply) == {"spoken_upto": 2, "cut": True} and (sid, tid) == ("S001", "T1")


def test_cut_to_heard_never_raises(monkeypatch):
    from prototype.api import db
    from prototype.api.plux import chat_store

    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr(db, "cursor", boom)
    assert chat_store.cut_to_heard("S001", "T1", 1) is False
