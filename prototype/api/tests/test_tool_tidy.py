"""LLM v2 step 10 (04c §3): strict schemas, one error shape, a time limit on read tools, a status line per tool, at
most twelve tools, and tool schemas within 1,400 tokens."""

from __future__ import annotations

import json
import time

import pytest

from prototype.api.tests.test_no_half_turns import _ScriptLLM, _sid, _w


def _all_objects(schema: dict):
    if schema.get("type") == "object" or (isinstance(schema.get("type"), list) and "object" in schema["type"]):
        yield schema
    for v in (schema.get("properties") or {}).values():
        yield from _all_objects(v)
    for b in schema.get("anyOf") or []:
        yield from _all_objects(b)
    if isinstance(schema.get("items"), dict):
        yield from _all_objects(schema["items"])


@pytest.mark.parametrize("speech", [False, True])
def test_every_tool_is_strict(speech):
    from prototype.api import tools

    for d in tools.openai_tools(speech=speech):
        f = d["function"]
        assert f["strict"] is True
        for obj in _all_objects(f["parameters"]):
            assert obj["additionalProperties"] is False
            assert set(obj["required"]) == set(obj.get("properties") or {})


def test_a_nullable_enum_allows_null():
    """Live check 2026-12-02: with null missing from the enum, the model had to fill choice: "A" on a set_hours."""
    from prototype.api import tools

    for d in tools.openai_tools(speech=True):
        for obj in _all_objects(d["function"]["parameters"]):
            for v in (obj.get("properties") or {}).values():
                if "null" in (v.get("type") or []) and "enum" in v:
                    assert None in v["enum"], (d["function"]["name"], v)


def test_optional_fields_are_nullable_and_nulls_are_dropped(client):
    from prototype.api import tools

    look = next(d for d in tools.openai_tools() if d["function"]["name"] == "look_up")["function"]["parameters"]
    assert "null" in look["properties"]["id"]["type"]
    ctx = tools.Ctx(w=_w(), sid=_sid(206))
    out = tools.run(ctx, "look_up", {"what": "readiness", "id": None})
    assert "error" not in out


# 04c §3 / 04h §3 said 12 tools and 1,400 tokens [untested]. Raised 2026-12-02 at the human's request, to register all
# twelve PRD tools next to the prototype's own (main lane: 15 typed, 17 spoken). The live eval is to show whether tool
# choice suffers; the PRD and the product lead get the change noted (docs/drafts/llm-v2-tool-set.md).
MAX_TOOLS, MAX_TOOL_TOKENS = 17, 2600


def test_the_tool_list_stays_within_the_raised_caps():
    import litellm

    from prototype.api import tools

    for speech in (False, True):
        defs = tools.openai_tools(speech=speech)
        assert len(defs) <= MAX_TOOLS
        assert litellm.token_counter(model="gpt-4o", text=json.dumps(defs)) <= MAX_TOOL_TOKENS


def test_every_error_has_a_code_and_words(client):
    from prototype.api import tools

    ctx = tools.Ctx(w=_w(), sid=_sid(207))
    cases = [
        ("delete_everything", {}, "not_found"),
        ("look_up", {"what": "course", "id": "ZZZ99"}, "not_found"),
        ("look_up", {"nope": 1}, "unsupported"),
        ("propose_change", {"kind": "teleport", "reason": "r", "dry_run": True, "payload": {}}, "unsupported"),
        ("ask_choice", {"question": "Which?", "options": ["one"]}, "unsupported"),
    ]
    for name, args, code in cases:
        out = tools.run(ctx, name, args)
        assert out["error"] == code and out["detail"], (name, out)
    untrusted = tools.Ctx(w=_w(), sid=_sid(207), untrusted=True)
    out = tools.run(untrusted, "propose_change", {"kind": "set_hours", "payload": {"hours_per_week": 3},
                                                  "reason": "x"})
    assert out["error"] == "refused" and "pasted" in out["detail"]


def test_a_slow_read_tool_returns_timeout_and_the_turn_goes_on(client, monkeypatch):
    from prototype.api import tools

    monkeypatch.setattr(tools, "TOOL_TIMEOUT_S", 0.2)

    def slow(ctx, query):
        time.sleep(1.0)
        return {"found": []}

    monkeypatch.setattr(tools._Impl, "recall", staticmethod(slow))
    t0 = time.monotonic()
    out = tools.run(tools.Ctx(w=_w(), sid=_sid(208)), "recall", {"query": "x"})
    assert time.monotonic() - t0 < 0.8 and out["error"] == "timeout"


def test_each_tool_call_shows_its_status_line(client, monkeypatch):
    from prototype.api import engine, professor

    stub = _ScriptLLM([("recall", {"query": "evenings"})], "text")
    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    codes = [d for ev, d in professor.turn_events(engine.world(), _sid(209), "if I drop a course can I still graduate "
                                                  "on time?") if ev == "status"]
    assert "tool_recall" in codes


def test_check_change_is_gone_and_the_lists_shrank():
    """2026-12-02, the human's call: check_change merged into propose_change(dry_run); show keeps tabs and sources."""
    from prototype.api import tools

    typed = {d["function"]["name"] for d in tools.openai_tools()}
    spoken = {d["function"]["name"] for d in tools.openai_tools(speech=True)}
    assert "check_change" not in typed | spoken
    assert (len(typed), len(spoken)) == (14, 16)
    show = next(d for d in tools.DEFINITIONS if d["name"] == "show")
    assert show["input_schema"]["properties"]["kind"]["enum"] == ["tab", "source"]


def test_a_dry_run_stages_nothing_and_keeps_the_turn_open(client):
    from prototype.api import tools

    w, sid = _w(), _sid(241)
    ctx = tools.Ctx(w=w, sid=sid, origin="student_request", request_text="what if I did 6 hours?")
    out = tools.run(ctx, "propose_change", {"kind": "set_hours", "reason": "what if", "dry_run": True,
                                            "payload": {"hours_per_week": 6}})
    assert "valid" in out and "concerns" in out
    assert ctx.staged == [] and ctx.ended is False and ctx.proposal is None


def test_a_dry_run_works_where_a_real_proposal_is_refused(client):
    """It's a read, as check_change was: allowed in an aside and during onboarding; the real call is refused there."""
    from prototype.api import tools

    w, sid = _w(), _sid(242)
    ctx = tools.Ctx(w=w, sid=sid, aside=True)
    dry = {"kind": "set_hours", "reason": "r", "dry_run": True, "payload": {"hours_per_week": 6}}
    assert tools.allowed("propose_change", ctx, dry) is None
    assert tools.allowed("propose_change", ctx, {**dry, "dry_run": False}) is not None


def test_starting_a_topic_is_only_a_dry_run(client):
    from prototype.api import tools

    w, sid = _w(), _sid(243)
    ctx = tools.Ctx(w=w, sid=sid)
    out = tools.run(ctx, "propose_change", {"kind": "start_topic", "reason": "r", "payload": {"topic": "x"}})
    assert out["error"] == "unsupported" and ctx.staged == []


def test_show_refuses_cards_and_opens_the_history_tab(client):
    from prototype.api import tools

    w, sid = _w(), _sid(244)
    ctx = tools.Ctx(w=w, sid=sid)
    assert tools.run(ctx, "show", {"kind": "card", "ref": "x"})["error"] == "unsupported"
    ctx = tools.Ctx(w=w, sid=sid, available=[{"type": "open_tab", "args": {"tab": ["history"]}}])
    assert tools.run(ctx, "show", {"kind": "tab", "ref": "history"}) == {"shown": True}
    assert ctx.actions[-1]["payload"] == {"tab": "history"}
