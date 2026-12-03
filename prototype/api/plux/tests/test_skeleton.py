"""T050 Track A checks: the skeleton's contract, with no model, no key and no network.

    PYTHONPATH=. python -m pytest prototype/api/plux/tests -q
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from prototype.api.plux import budget, calls, claims, lanes, persona, tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger

PLUX = Path(__file__).resolve().parents[1]


# -- tools (04h §3) ------------------------------------------------------------------------------------------
def test_twelve_strict_tools():
    names = [t["function"]["name"] for t in tools.TOOLS]
    assert names == list(tools.NAMES) and len(names) == 12
    for t in tools.TOOLS:
        f = t["function"]
        assert f["strict"] is True
        p = f["parameters"]
        assert p["additionalProperties"] is False
        assert sorted(p["required"]) == sorted(p["properties"]), f["name"]  # strict: every field listed


def test_tool_list_fits_1400_tokens():
    assert budget.tokens(json.dumps(tools.TOOLS, separators=(",", ":"))) <= 1400


def test_one_error_shape():
    r = tools.error("not_found", tool="x")
    assert set(r) == {"error", "detail"} and r["error"] in tools.ERRORS
    with pytest.raises(ValueError):
        tools.error("oops")


def test_bad_args_return_the_error_shape():
    r = tools.validate("open_lesson", {"card": "arrays", "level": "expert"})
    assert r is not None and r["error"] == "blocked"


# -- lanes (04c §2): code picks the lane ---------------------------------------------------------------------
@pytest.mark.parametrize("ctx,text,want", [
    ({"btw": True}, "/btw what is a stack", "side"),
    ({}, "/btw what is a stack", "side"),
    ({"off_record": True}, "hi", "offrecord"),
    ({"event": "session_start"}, "", "system"),
    ({"page": {"modality_session": 1, "kind": "M5"}}, "hi", "roleplay"),
    ({"page": {"screen": "talk"}}, "hi", "talk"),
    ({"page": {"screen": "today"}, "goal": None}, "hi", "talk"),
    ({"page": {"screen": "today"}}, "hi", "main"),
])
def test_code_picks_the_lane(ctx, text, want, monkeypatch):
    monkeypatch.setenv(lanes.FLAG, "1")  # talk and role play are phase L, off by default (test_lanes_l.py)
    assert lanes.choose(ctx, text) == want


def test_untrusted_turn_drops_write_tools():
    assert not lanes.offered("main", untrusted=True) & {"update_profile", "propose_change", "forget"}
    assert lanes.offered("side") == {"search_notes", "recall", "remember"}
    assert lanes.offered("roleplay") == set() and lanes.offered("system") == set()


# -- the call registry (04g §1, R-269) -----------------------------------------------------------------------
def test_every_call_type_is_registered():
    """Each Plux call type is a row in the base's registry (the door refuses any other)."""
    from prototype.api.modeldoor import registry
    for c in calls.CALLS.values():
        assert c.prompt_version and c.in_cap > 0 and c.fallback
        assert registry.get(c.type) is not None, f"{c.type} is not in modeldoor/registry.py"


def test_no_litellm_in_plux():
    """No LiteLLM anywhere in Plux: every call goes through the base's model door (prototype/api/modeldoor)."""
    offenders = []
    for p in PLUX.rglob("*.py"):
        if "tests" in p.parts:
            continue
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                if any(m.split(".")[0] == "litellm" for m in mods):
                    offenders.append(p.name)
    assert not offenders
    assert budget.sizes()["calls_outside_registry"] == 0


def test_no_model_name_in_code():
    for p in PLUX.rglob("*.py"):
        if "tests" in p.parts:
            continue
        text = p.read_text(encoding="utf-8").lower()
        for bad in ("gpt-", "claude-", "gemini", "openai/", "openrouter/", "anthropic/"):
            assert bad not in text, f"{p.name} names a model ({bad})"


# -- persona (R-040) and budgets (04c §5) --------------------------------------------------------------------
def test_persona_block_versioned_and_small():
    p = persona.load()
    assert p.version and len(p.sha) == 12 and budget.tokens(p.block) <= 600


def test_rules_and_persona_reach_the_cache_floor():
    s = budget.sizes()
    assert s["rules_tokens"] + s["persona_tokens"] >= 1024


# -- the turn, fake mode, no key ----------------------------------------------------------------------------
def test_fake_mode_turn_with_no_key(monkeypatch):
    for k in ("LLM_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("LLM_FAKE", "1")
    out = run_turn(TurnIn(student_id="S001", text="what should I do next", context={"page": {"screen": "today"}}),
                   ledger=MemoryLedger())
    assert out.sentences and not out.error_text_shown and out.lane == "main"
    assert out.persona_sha == persona.load().sha


def test_failed_turn_commits_nothing():
    class Boom:
        def next(self, offered, messages=None):
            raise TimeoutError("first chunk missed")
    led = MemoryLedger()
    out = run_turn(TurnIn(student_id="S001", text="drop one course", context={}), model=Boom(), ledger=led)
    assert out.fallback_used and out.sentences and not led.rows and not out.error_text_shown


# -- the claim validator (R-259) ----------------------------------------------------------------------------
def test_reversed_prerequisite_is_blocked():
    g = claims.graph()
    a, b = sorted(e for e in g.requires if (e[1], e[0]) not in g.requires)[0]
    na, nb = g.names[a], g.names[b]
    assert claims.check(f"{na} builds on {nb}.", {})
    assert not claims.check(f"{nb} builds on {na}.", {})


def test_a_mention_is_not_a_claim():
    g = claims.graph()
    some = next(iter(g.names.values()))
    assert claims.check(f"Let's practise {some} today.", {})


def test_numbers_must_come_from_tool_results():
    ctx = {"tool_results": [{"n_items": 3}]}
    assert claims.check("You have 3 questions in this check.", ctx)
    assert not claims.check("You have 7 questions in this check.", ctx)
