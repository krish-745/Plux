"""PRD v2's twelve tools (04c §3) are all offered, each on its lanes (registered 2026-12-02 at the human's request;
the caps were raised the same day: see test_tool_tidy). The six registered here come from Claude-B (prototype/api/
v2tools: forget, update_profile, show_cards, open_lesson, start_modality) and the engine tab (checks.start_check)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from prototype.api.tests.test_no_half_turns import _ScriptLLM, _sid, _w

DOC = Path(__file__).resolve().parents[3] / "docs" / "prd_v2" / "04c-agent-and-tools.md"


def prd_tools() -> dict[str, set[str]]:
    """{tool name: lanes} from 04c §3's table: rows `| n | \\`name(args)\\`... | returns | writes | lanes | untrusted |`."""
    text = DOC.read_text(encoding="utf-8")
    section = text[text.index("## 3. The twelve tools"):text.index("## 4.")]
    out = {}
    for line in section.splitlines():
        m = re.match(r"\|\s*\d+\s*\|\s*`(\w+)\(", line)
        if m:
            lanes_cell = [c.strip() for c in line.strip().strip("|").split("|")][4]
            out[m.group(1)] = {re.sub(r"\s*\(.*?\)", "", x).strip() for x in lanes_cell.split(",") if x.strip()}
    return out


def _names(**kw) -> set[str]:
    from prototype.api import tools

    return {d["function"]["name"] for d in tools.openai_tools(**kw)}


def test_the_prd_table_has_twelve_tools():
    got = prd_tools()
    assert len(got) == 12 and got["start_check"] == {"main"} and "side" in got["search_notes"]


@pytest.mark.parametrize("lane", ["main", "side", "talk"])
def test_every_prd_tool_is_offered_on_its_lanes(lane):
    for speech in (False, True):
        offered = _names(speech=speech, lane=lane)
        want = {name for name, lanes in prd_tools().items() if lane in lanes}
        assert want <= offered, (lane, speech, want - offered)


def test_a_tool_is_not_offered_outside_its_lanes():
    assert "start_check" not in _names(lane="talk") and "start_check" not in _names(lane="side")
    assert _names(lane="side") >= {"search_notes", "recall", "remember"}
    assert not ({"forget", "show_cards", "open_lesson", "start_modality", "update_profile"} & _names(lane="side"))


def test_an_untrusted_turn_keeps_the_offer_tools_and_drops_the_write_tools():
    names = _names(untrusted=True)
    assert {"show_cards", "open_lesson", "start_modality", "start_check"} <= names
    assert not ({"forget", "update_profile"} & names)


def test_the_new_tools_run_through_the_registry_and_keep_the_error_shape(client):
    from prototype.api import tools

    ctx = tools.Ctx(w=_w(), sid=_sid(212))
    out = tools.run(ctx, "start_check", {"kind": "teleport", "card": "dijkstra"})
    assert "error" in out and out["error"] in tools.CODES
    out = tools.run(ctx, "show_cards", {"ids": ["dijkstra"], "around": None})
    assert "error" not in out, out
    assert any(a.get("type") == "show" for a in ctx.actions)
    untrusted = tools.Ctx(w=_w(), sid=_sid(212), untrusted=True)
    assert tools.run(untrusted, "forget", {"id": 1})["error"] == "refused"


def test_every_tool_has_a_status_line_in_the_dock():
    from prototype.api import tools

    copy = (Path(__file__).resolve().parents[2] / "web" / "lib" / "copy.ts").read_text(encoding="utf-8")
    for name in _names(speech=True) - {"ask_choice"}:
        assert f"tool_{name}:" in copy, name
    assert tools.status_line("forget") == "Forgetting that"


def test_a_show_tool_sends_a_show_event_and_puts_the_card_in_the_reply(client, monkeypatch):
    from prototype.api import engine, professor

    stub = _ScriptLLM([("show_cards", {"ids": ["dijkstra"], "around": None})], "text")
    monkeypatch.setattr(professor, "get_llm", lambda: stub)
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    evs = list(professor.turn_events(engine.world(), _sid(213), "if I drop a course can I still graduate on time?"))
    shows = [d for ev, d in evs if ev == "show"]
    assert shows and shows[0]["kind"] == "cards"
    final = [d for ev, d in evs if ev == "final"][0]
    assert any(a.get("type") == "show" and a.get("kind") == "cards" for a in final["actions"])
