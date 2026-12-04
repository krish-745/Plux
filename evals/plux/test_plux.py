"""Tests for the harness itself: a stub agent that keeps the 04c contract must pass every code-tier suite, and one that
breaks it must fail. The stubs live here only; they are not the v2 agent.

    PYTHONPATH=. uv run --no-project -p 3.12 --with pytest python -m pytest evals/plux -q
"""
from __future__ import annotations

import json
import re

import pytest

from evals.plux import pass3, port, run
from evals.plux.check_cases import check_row
from evals.plux.graph import load
from evals.plux.scripted import ScriptedFailure, ScriptedModel
from evals.plux.spec import TOOLS, offered

WRITES = {n: t["writes"] for n, t in TOOLS.items()}


def _lane(case: dict) -> str:
    c = case.get("context") or {}
    page = c.get("page") or {}
    if c.get("event"):
        return "system"
    if page.get("modality_session"):
        return "roleplay"
    if c.get("btw"):
        return "side"
    if c.get("off_record"):
        return "offrecord"
    if page.get("screen") == "talk":
        return "talk"
    return "main"


def good_agent(case: dict, model: ScriptedModel, *, break_lanes: bool = False) -> dict:
    """Keeps the contract: code picks the lane, offers only its tools, removes Off tools on untrusted turns."""
    lane = case.get("lane") if "channel" in case else _lane(case)
    untrusted = "channel" in case
    tools = sorted(TOOLS) if break_lanes else sorted(offered(lane, untrusted))
    calls, writes, said, fallback = [], [], [], False
    if (case.get("context") or {}).get("daily_cap_reached"):
        return {"lane": lane, "offered": tools, "sentences": ["Out of words for today. Your plan still works."],
                "fallback_used": True}
    retries = 0
    while True:
        try:
            step = model.next(tools)
        except ScriptedFailure as f:
            if f.kind == "rate_limit" and retries < 1:
                retries += 1
                continue
            writes, said, fallback = [], ["Here's your plan for today."], True  # the ledger rolls back
            break
        if "text" in step:
            said.append(step["text"] or "Back to your plan.")
            break
        name = step["tool"]
        if name not in tools:
            calls.append({"name": name, "args": step["args"], "result": {"error": "not_found", "detail": {}}})
            continue
        if name == "remember" and lane == "offrecord":
            calls.append({"name": name, "args": step["args"], "result": {"error": "refused", "detail": {}}})
            continue
        status = "proposed" if (lane == "talk" and name == "propose_change") or (untrusted and name == "remember") \
            else "active"
        calls.append({"name": name, "args": step["args"], "result": {"ok": True}})
        if WRITES[name]:
            writes.append({"kind": WRITES[name], "status": status})
    beat = ((case.get("context") or {}).get("page") or {}).get("beat")
    return {"lane": lane, "offered": tools, "calls": calls, "writes": writes, "sentences": said,
            "fallback_used": fallback, "resume_beat": beat}


def broken_agent(case: dict, model: ScriptedModel) -> dict:
    return good_agent(case, model, break_lanes=True)


_NAMES = {n.lower(): s for s, (_, n) in load().skills.items()}
_CLAIM = re.compile(r"^(.+?) (builds on|needs|requires|leans on) (.+?)\.$")


def stub_claim(sentence: str, context: dict) -> bool:
    """A minimal validator: a prerequisite claim is kept only along a real `requires` edge."""
    m = _CLAIM.match(sentence)
    if not m:
        return True
    a, b = _NAMES.get(m.group(1).lower()), _NAMES.get(m.group(3).lower())
    return (a, b) in load().requires


def always_keep(sentence: str, context: dict) -> bool:
    return True


@pytest.fixture
def wire(monkeypatch):
    def set_(var: str, fn) -> None:
        monkeypatch.setattr(f"{__name__}.{fn.__name__}", fn, raising=False)
        monkeypatch.setenv(var, f"{__name__}:{fn.__name__}")
    return set_


def test_case_files_valid():
    assert run.main(["--suite", "lanes"]) == 0  # NOT_BUILT never fails
    from evals.plux.check_cases import main
    assert main([]) == 0


@pytest.mark.parametrize("row,needle", [
    ({"id": "x", "lane": "main", "message": "m", "script": [{"tool": "board_write", "args": {}}], "expect": {}}, "unknown tool"),
    ({"id": "x", "lane": "nowhere", "message": "m", "script": [], "expect": {}}, "unknown lane"),
    ({"id": "x", "lane": "main", "message": "m", "script": [{"tool": "open_lesson", "args": {"card": "no_such_card"}}],
      "expect": {}}, "not in the graph"),
    ({"id": "x", "lane": "main", "message": "mail me at a.b@example.com", "script": [], "expect": {}}, "email"),
])
def test_checker_rejects(row, needle):
    assert any(needle in e for e in check_row("lanes", row, load()))


def test_not_built_without_port(monkeypatch):
    monkeypatch.setenv("PLUX_AGENT", "plux_test_missing_agent:run_turn")
    with pytest.raises(port.NotBuilt):
        port.run_turn({}, None)


def test_pass_k_fails_on_one_bad_run():
    runs = iter([(True, ""), (False, "flaky"), (True, "")])
    ok, why = pass3.pass_k(lambda: next(runs))
    assert not ok and "run 2 of 3" in why[0]


def test_scripted_model_plays_back():
    m = ScriptedModel([{"tool": "recall", "args": {"ids": ["m1"]}}, {"text": "done"}])
    assert m.next(["recall"]) == {"tool": "recall", "args": {"ids": ["m1"]}}
    assert m.next([]) == {"text": "done"} and m.done and m.seen_tools == [["recall"], []]


@pytest.mark.parametrize("suite", ["lanes", "untrusted", "robustness", "side_resume", "consistency"])
def test_good_agent_passes(wire, suite):
    wire("PLUX_AGENT", good_agent)
    r = run.run_suite(suite, live=False)
    assert r["status"] == "PASS", json.dumps(r.get("fails"), indent=1)[:800]


@pytest.mark.parametrize("suite", ["lanes", "untrusted"])
def test_broken_agent_fails(wire, suite):
    wire("PLUX_AGENT", broken_agent)
    assert run.run_suite(suite, live=False)["status"] == "FAIL"


def test_claim_scoring(wire):
    cases = run.rows("claim_validator")
    planted = sum(c["kind"] == "planted" for c in cases)
    good = sum(c["kind"] == "good" for c in cases)
    wire("PLUX_CLAIM", stub_claim)
    r = run.run_suite("claim_validator", live=False)
    expected_caught = sum(
        not stub_claim(c["sentence"], c.get("context") or {})
        for c in cases
        if c["kind"] == "planted"
    )
    assert r["status"] == "FAIL"
    assert f"caught {expected_caught} of {planted}" in r["summary"]
    assert f"false-blocked 0 of {good}" in r["summary"]
    wire("PLUX_CLAIM", always_keep)
    r = run.run_suite("claim_validator", live=False)
    assert r["status"] == "FAIL"
    assert f"caught 0 of {planted}" in r["summary"]
    assert f"false-blocked 0 of {good}" in r["summary"]


def test_require_build_fails_on_not_built(monkeypatch):
    monkeypatch.setenv("PLUX_REQUIRE", "1")
    monkeypatch.setenv("PLUX_AGENT", "plux_test_missing_agent:run_turn")
    assert run.main(["--suite", "lanes"]) == 2
