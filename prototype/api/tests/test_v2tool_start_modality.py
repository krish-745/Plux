"""LLM v2 tool 11, start_modality(kind, card, instructions) (04c §3; 04h §3 plus `instructions`; 03 MOD-10 to MOD-12).

Decided 2026-12-02: a black box. Code decides whether the modality is offered (MOD-11's table, by the goal's name;
MOD-12: the student asked for it by name), then hands Plux's instructions for the session (setup, focus, rubric,
minutes) to handoff.deliver as a `modality` card the student taps to start. The runner is a TODO: until one registers,
session_id and brief_id are null. It only offers, so it runs on untrusted turns; lanes main and talk."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import handoff
from prototype.api.v2tools import start_modality as M

INS = {"setup": "A technical round for a backend role", "focus": ["Explain Kruskal's algorithm", "Trade-offs"],
       "rubric": ["Correctness", "Clarity"], "minutes": 15}


@pytest.fixture(autouse=True)
def seams(monkeypatch):
    monkeypatch.setattr(M, "_kinds", lambda: {"kruskal_mst": "skill", "graphs": "topic"})
    monkeypatch.setattr(M, "_goal_name", lambda ctx: ctx.goal)
    monkeypatch.setattr(handoff, "RUNNERS", {})


def ctx(goal="Software engineer", text="", **kw):
    base = dict(sid="s1", untrusted=False, actions=[], staged=[], lane="main", page=None, focused=None,
                goal=goal, request_text=text)
    base.update(kw)
    return SimpleNamespace(**base)


def a(**kw):
    base = {"kind": "M5", "card": "kruskal_mst", "instructions": INS}
    base.update(kw)
    return base


def test_schema():
    p = M.TOOL["parameters"]
    assert M.TOOL["name"] == "start_modality" and M.TOOL["strict"] is True
    assert p["required"] == ["kind", "card", "instructions"] and p["additionalProperties"] is False
    assert p["properties"]["kind"]["enum"] == ["M3", "M4", "M5", "M6", "M7", "M8", "M9", "M11"]
    assert p["properties"]["card"] == {"type": ["string", "null"]}
    assert p["properties"]["instructions"]["required"] == ["setup", "focus", "rubric", "minutes"]
    assert M.LANES == ("main", "talk") and M.ON_UNTRUSTED is True and M.STATUS == "Setting it up"


def test_offered_kind_puts_a_tap_card_with_the_instructions():
    c = ctx(page={"screen": "card", "topic": "kruskal_mst"})
    out = M.run(c, a())
    assert out == {"session_id": None, "kind": "M5", "brief_id": None, "card": "kruskal_mst", "note": M.NOTE}
    data = c.actions[0]["data"]
    assert c.actions[0]["kind"] == "modality"
    assert data["tool"] == "start_modality" and data["kind"] == "M5" and data["name"] == "Voice mock interview"
    assert data["instructions"] == INS and data["state"] == "offered" and data["run"] is None
    assert data["context"]["page"] == {"screen": "card", "topic": "kruskal_mst"}
    assert c.staged == []


def test_not_offered_by_default_lists_what_is():
    c = ctx(goal="Software engineer")
    assert M.run(c, a(kind="M6")) == {"not_offered": "M6", "offered": ["M3", "M4", "M5", "M8", "M9", "M11"]}
    assert c.actions == []
    assert M.run(ctx(goal="Founder"), a(kind="M4"))["not_offered"] == "M4"


def test_asking_by_name_overrides_the_table():
    out = M.run(ctx(goal="Software engineer", text="can we do a role play with an investor?"), a(kind="M6"))
    assert out["kind"] == "M6" and "not_offered" not in out


def test_unknown_goal_offers_everything():
    assert M.run(ctx(goal=None), a(kind="M7"))["kind"] == "M7"
    assert M.run(ctx(goal="Quant"), a(kind="M7"))["kind"] == "M7"


def test_goal_names_map_to_rows():
    assert M.row_for("AI engineer") == "ai" and M.row_for("Software engineer") == "software"
    assert M.row_for("Higher studies (MS/PhD)") == "higher" and M.row_for("UPSC civil services") == "civil"
    assert M.row_for("Founder") == "founder" and M.row_for("Product designer") == "designer"


def test_a_registered_runner_returns_the_session():
    handoff.register("start_modality", lambda h: {"session_id": 7, "brief_id": "rp_investor_1"})
    out = M.run(ctx(), a())
    assert out == {"session_id": 7, "kind": "M5", "brief_id": "rp_investor_1", "card": "kruskal_mst"}


def test_card_is_optional_but_checked():
    assert M.run(ctx(), a(card=None))["card"] is None
    assert M.run(ctx(), a(card="graphs")) == {"error": "not_found", "detail": {"card": "graphs"}}


def test_bad_kind_or_missing_instructions():
    assert M.run(ctx(), a(kind="M2"))["error"] == "unsupported"
    assert M.run(ctx(), a(instructions=None))["error"] == "unsupported"
    assert M.run(ctx(), a(instructions={"setup": "", "focus": [], "rubric": None, "minutes": None}))["error"] \
        == "unsupported"


def test_runs_on_untrusted_turns_but_not_in_side_lane():
    assert M.run(ctx(untrusted=True), a())["kind"] == "M5"
    assert M.run(ctx(lane="side"), a())["error"] == "not_found"
