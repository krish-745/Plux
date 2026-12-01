"""LLM v2 step 5 (llm_v2_a §2 "Ledger: no half-applied turns"): a tool that writes only stages its write and tells the
model what would happen. The turn commits the staged writes once, when its final round ends well. A model failure,
a timeout or the round cutoff before the final round discards them, so a failed turn leaves no row behind."""

from __future__ import annotations

import pytest

from prototype.api import db

REMEMBER = {"type": "about", "name": "works-evenings", "description": "Works in the evenings",
            "body": "The student said they work in the evenings."}


def _w():
    from prototype.api.engine import world

    return world()


def _sid(i: int) -> str:
    ids = list(_w().student_ids)
    return ids[i % len(ids)]


def _clear(sid: str) -> None:
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_memory_log WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_memory_tombstones WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_proposals WHERE student_id=%s", (sid,))


def _memories(sid: str) -> list[str]:
    from prototype.api import memory_store

    return [r["name"] for r in memory_store.rows(sid)]


class _Res:
    def __init__(self, ok=True, text="", error_kind=None):
        self.ok, self.text, self.error_kind = ok, text, error_kind
        self.fake, self.cached, self.thinking, self.effort = False, False, None, "low"


class _ScriptLLM:
    """Each complete_tools round plays the next step: a list of tool calls, or a failed call."""

    class ds:
        llm_fake = False
        llm_model = "openrouter/openai/gpt-5.4-mini"

    def __init__(self, *steps):
        self.steps = list(steps)
        self.door = self

    def complete_tools(self, *, call_type, messages, tools):
        step = self.steps.pop(0) if self.steps else "text"
        if step == "fail":
            return _Res(ok=False, error_kind="other"), []
        if step == "text":
            return _Res(text="Noted, I'll keep that in mind."), []
        return _Res(), [{"id": f"c{i}", "name": name, "arguments": args, "raw": "{}"}
                        for i, (name, args) in enumerate(step)]

    def messages(self, kind, msgs, **k):
        return _Res(text="Noted, I'll keep that in mind."), None

    def _count(self, *a):
        pass

    def note_fallback(self, *a):
        pass


def _turn(client, monkeypatch, sid, stub, text="if I drop a course can I still graduate on time?"):
    from prototype.api import professor

    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    return client.post("/api/professor/turn", json={"student_id": sid, "text": text}).json()


def test_a_memory_staged_before_the_model_fails_is_never_saved(client, monkeypatch):
    sid = _sid(190)
    _clear(sid)
    r = _turn(client, monkeypatch, sid, _ScriptLLM([("remember", REMEMBER)], "fail"))
    assert "works-evenings" not in _memories(sid)
    assert r["source"] == "template"


def test_a_memory_staged_in_a_turn_that_ends_well_is_saved(client, monkeypatch):
    sid = _sid(191)
    _clear(sid)
    _turn(client, monkeypatch, sid, _ScriptLLM([("remember", REMEMBER)], "text"))
    assert "works-evenings" in _memories(sid)


def test_a_round_cut_by_the_clock_discards_what_it_staged(client, monkeypatch):
    from prototype.api.modeldoor import door

    sid = _sid(192)
    _clear(sid)

    class _Slow(_ScriptLLM):
        def complete_tools(self, **kw):
            out = super().complete_tools(**kw)
            door.current_deadline().started -= 7.5  # the first round ran past the 7 s cutoff
            return out

    _turn(client, monkeypatch, sid, _Slow([("remember", REMEMBER)], "text"))
    assert "works-evenings" not in _memories(sid)


def test_the_model_hears_what_would_happen_before_anything_is_written(client, monkeypatch):
    from prototype.api import tools

    sid = _sid(193)
    _clear(sid)
    ctx = tools.Ctx(w=_w(), sid=sid, origin="student_request", request_text="set my hours")
    h = _w().profile(sid).weekly_hours_available
    out = tools.run(ctx, "propose_change", {"kind": "set_hours", "payload": {"hours_per_week": h + 1},
                                            "reason": "more time"})
    assert out["status"] == "proposed" and out.get("staged") is True
    mem = tools.run(ctx, "remember", REMEMBER)
    assert mem["status"] == "staged"
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_proposals WHERE student_id=%s", (sid,))
        assert cur.fetchone()["n"] == 0
    assert "works-evenings" not in _memories(sid)
    labels = tools.commit(ctx)
    assert labels == ["propose_change", "remember"]
    assert ctx.proposal["status"] == "proposed" and ctx.proposal.get("id")
    assert "works-evenings" in _memories(sid)


def test_discard_drops_every_staged_write(client):
    from prototype.api import tools

    sid = _sid(194)
    _clear(sid)
    ctx = tools.Ctx(w=_w(), sid=sid)
    tools.run(ctx, "remember", REMEMBER)
    assert tools.discard(ctx) == ["remember"] and tools.commit(ctx) == []
    assert "works-evenings" not in _memories(sid)


# ---------------- the dry run answers what the real write would ----------------

@pytest.mark.parametrize("case", ["valid_hours", "professor_goal", "untrusted", "compulsory"])
def test_the_dry_run_agrees_with_the_real_create(client, case):
    from prototype.api import proposals

    w = _w()
    sid = _sid(195)
    _clear(sid)
    h = w.profile(sid).weekly_hours_available
    other = next(g for g in w.kg.goals if g != w.profile(sid).goal_id)
    req = w.latest(sid)[1].get("programme", {}).get("required", [])
    args = {
        "valid_hours": ("set_hours", {"hours_per_week": h + 1}, dict(origin="student_request",
                                                                    request_text="set my hours")),
        "professor_goal": ("change_goal", {"goal_id": other}, dict(origin="professor")),
        "untrusted": ("set_hours", {"hours_per_week": h + 1}, dict(origin="student_request", untrusted=True)),
        "compulsory": ("reject_course", {"code": req[0] if req else "NONE"}, dict(origin="student_request")),
    }[case]
    kind, payload, kw = args
    dry = proposals.dry_create(w, sid, kind, payload, reason="x", **kw)
    real = proposals.create(w, sid, kind, payload, reason="x", **kw)
    assert dry["status"] == real["status"]
    assert dry.get("blocked_by") == real.get("blocked_by")
    assert real["status"] != "applied"  # these cases never move the plan, so the next case starts from the same one
