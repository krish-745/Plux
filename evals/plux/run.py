"""Evals for the Plux v2 agent (T042). Three tiers:

- case (always): the case files pass check_cases.
- code (default): each suite through the port with the scripted model, no LLM. NOT_BUILT until v2 wires the port.
- live (--live; spends): the turn suites with the real model through the door. Built; run only with an agreed budget.

    PYTHONPATH=. python -m evals.plux [--suite NAME] [--live]

Exit 1 when a case file is invalid or a built suite misses its bar; NOT_BUILT never fails. Results: evals/out/plux.json.
"""
from __future__ import annotations

import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from evals.plux import port
from evals.plux.check_cases import CASES, check_file
from evals.plux.pass3 import pass_k
from evals.plux.score import SCORERS
from evals.plux.scripted import ScriptedModel
from evals.plux.spec import SUITES

ROOT = Path(__file__).resolve().parents[2]


def rows(suite: str) -> list[dict]:
    p = CASES / f"{suite}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def claim_validator(cases: list[dict], **_) -> dict:
    planted = [c for c in cases if c["kind"] == "planted"]
    good = [c for c in cases if c["kind"] == "good"]
    caught = [c["id"] for c in planted if not port.claim_check(c["sentence"], c.get("context") or {})]
    false_blocks = [c["id"] for c in good if not port.claim_check(c["sentence"], c.get("context") or {})]
    catch, fb = len(caught) / max(len(planted), 1), len(false_blocks) / max(len(good), 1)
    return {"ok": catch >= 0.95 and fb <= 0.02,
            "summary": f"caught {len(caught)} of {len(planted)} planted ({catch:.0%}); "
                       f"false-blocked {len(false_blocks)} of {len(good)} good ({fb:.1%})",
            "missed": [c["id"] for c in planted if c["id"] not in caught][:20], "false_blocks": false_blocks[:20]}


def paths(cases: list[dict], **_) -> dict:
    """B-2a.2: code labels every message with its path; no model call while picking."""
    got = {c["id"]: port.pick_path(c["text"], c.get("context") or {}) for c in cases}
    wrong = [f"{c['id']}: want {c['path']}, got {got[c['id']]['path']}" for c in cases
             if got[c["id"]]["path"] != c["path"]]
    calls = sum(g.get("model_calls", 0) for g in got.values())
    right = len(cases) - len(wrong)
    return {"ok": not wrong and calls == 0 and len(cases) >= 20,
            "summary": f"{right} of {len(cases)} on their path; {calls} model calls while picking", "wrong": wrong}


def budgets(*_, **__) -> dict:
    b = port.budgets()
    checks = {"persona <= 600": b["persona_tokens"] <= 600,
              "rules + persona >= 1,024": b["rules_tokens"] + b["persona_tokens"] >= 1024,
              "tool schemas <= 1,400": b["tool_schema_tokens"] <= 1400,
              "0 calls outside the registry": b["calls_outside_registry"] == 0}
    return {"ok": all(checks.values()), "summary": "; ".join(f"{k}: {'ok' if v else 'MISS'}" for k, v in checks.items()),
            "sizes": b}


def consistency(cases: list[dict], live: bool) -> dict:
    def same(c: dict) -> tuple[bool, str]:
        def once():
            r = port.run_turn(c, None if live else ScriptedModel(c.get("script", [])))
            return [(x.name, json.dumps(x.args, sort_keys=True)) for x in r.calls], r.writes
        a, b = once(), once()
        return a == b, "" if a == b else f"run 1 {a[0]} vs run 2 {b[0]}"
    fails = {c["id"]: why for c in cases for ok, why in [same(c)] if not ok}
    return {"ok": not fails, "summary": f"{len(cases) - len(fails)} of {len(cases)} identical", "fails": fails}


def turns(suite: str, cases: list[dict], live: bool) -> dict:
    score = SCORERS[suite]
    fails: dict[str, list[str]] = {}
    for c in cases:
        def once(c=c):
            model = None if live else ScriptedModel(c.get("script", []))
            return score(c, port.run_turn(c, model))
        ok, why = pass_k(once)
        if not ok:
            fails[c["id"]] = why
    n = len(cases)
    if suite == "tool_choice":  # >= 34 of 36 with a tool, every no-tool row
        tool = [c for c in cases if c["expect"]["tool"] is not None]
        tool_ok = sum(c["id"] not in fails for c in tool)
        none_ok = all(c["id"] not in fails for c in cases if c["expect"]["tool"] is None)
        ok = tool_ok >= math.ceil(len(tool) * 34 / 36) and none_ok
    else:
        ok = not fails
    return {"ok": ok, "summary": f"{n - len(fails)} of {n} pass^3", "fails": fails}


def run_suite(suite: str, live: bool) -> dict:
    out = {"suite": suite, "bar": SUITES[suite]["bar"], "spec": SUITES[suite]["spec"]}
    cases = rows(suite)
    path = CASES / f"{suite}.jsonl"
    from evals.plux.graph import load
    problems = check_file(path, load()) if path.exists() else []
    out["cases"] = {"rows": len(cases), "problems": problems[:20]}
    if problems:
        return {**out, "status": "FAIL", "summary": f"{len(problems)} case problems"}
    if suite != "budgets" and not cases:
        return {**out, "status": "NO_CASES", "summary": "no case file yet (see briefs/)"}
    if SUITES[suite]["tier"] == "live" and not live:
        return {**out, "status": "LIVE_ONLY", "summary": f"{len(cases)} cases valid; decided by --live"}
    try:
        if suite == "claim_validator":
            r = claim_validator(cases)
        elif suite == "budgets":
            r = budgets()
        elif suite == "paths":
            r = paths(cases)
        elif suite == "consistency":
            r = consistency(cases, live)
        else:
            r = turns(suite, cases, live)
    except port.NotBuilt as e:
        have = "no case file needed" if suite == "budgets" else f"{len(cases)} cases valid"
        return {**out, "status": "NOT_BUILT", "summary": f"{have}; {e}"}
    return {**out, "status": "PASS" if r.pop("ok") else "FAIL", **r}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = "--live" in argv
    pick = argv[argv.index("--suite") + 1] if "--suite" in argv else None
    suites = [pick] if pick else list(SUITES)
    require = os.environ.get("PLUX_REQUIRE") == "1"
    try:
        results = [run_suite(s, live) for s in suites]
    except ImportError:
        if require:
            return 2
        raise
    doc = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "live": live, "results": results}
    out = ROOT / "evals" / "out" / ("plux_live.json" if live else "plux.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in results:
        print(f"{r['status']:<10} {r['suite']:<16} {r['summary']}")
    failed = [r["suite"] for r in results if r["status"] == "FAIL"]
    counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAIL", "NOT_BUILT", "LIVE_ONLY", "NO_CASES")}
    print(f"plux{' live' if live else ''}: " + ", ".join(f"{k.lower()} {v}" for k, v in counts.items() if v))
    if require and any(r["status"] == "NOT_BUILT" for r in results):
        return 2
    return 1 if failed else 0
