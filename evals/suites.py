"""The suite registry for `python -m evals` (docs/architecture/prototype-1-1-part5-admin-and-testing.md section E).

A suite is a function returning {"status": PASS | FAIL | SKIP | NOT_BUILT, "summary": str, ...}. Slots that later
workers fill are registered as NOT_BUILT so the quick summary names them instead of hiding them. To fill a slot, replace
its `_slot(...)` line with a real function (or point it at your module's `run()`), and keep the return shape.

`quick` is the fast tier: no model call (LLM_FAKE or no key), no long simulation. Run time is a few seconds
plus the Postgres start of the injection suite.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _slot(name: str, owner: str):
    def run(**_) -> dict:
        return {"status": "NOT_BUILT", "summary": f"slot reserved for {owner}"}
    run.__name__ = name
    return run


def sources(**_) -> dict:
    """R2: share of questions, notes and resources whose source resolves, per graph; fails on a label that leaks a title or path."""
    from evals.sources.coverage import GRAPHS, run

    r = run()
    low = {g: {k: v["share"] for k, v in r[g].items() if v["total"]} for g in GRAPHS}
    leaks = r["_checks"]["labels_containing_a_title_or_dev_path"]
    return {"status": "FAIL" if leaks else "PASS", "summary": f"label leaks {leaks}; shares {low}", "detail": r}


def onboarding(**_) -> dict:
    """E1-E3. Needs the compose `db` service. No model is called. Not in --quick (it builds its own database)."""
    r = subprocess.run([sys.executable, "-m", "evals.onboarding"], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
    return {"status": "PASS" if r.returncode == 0 else "FAIL", "summary": tail[:200]}


def side_questions(**_) -> dict:
    """E6 / A4: 20 side questions through the Professor on its own database; needs the compose `db` service. Runs with
    LLM_FAKE=1 here (template answers); `python -m evals.side_questions --real` is the opt-in real-model run. Not in --quick."""
    r = subprocess.run([sys.executable, "-m", "evals.side_questions", "--out", str(ROOT / "evals" / "out" / "side_questions_fake.json")], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1", "LLM_FAKE": "1"})
    tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
    return {"status": "PASS" if r.returncode == 0 else "FAIL", "summary": tail[:200]}


def injection(**_) -> dict:
    from evals.injection import run as inj

    return inj.run_suite()


def cost_latency(**_) -> dict:
    """V8: the scripted session three times in fake mode (no outbound call). Not in --quick: three resets take minutes."""
    from evals.cost_latency import run as cl

    return cl.run_suite()


def _conv(mod: str):
    def run(**_) -> dict:
        r = subprocess.run([sys.executable, "-m", f"evals.{mod}"], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
        tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
        return {"status": "PASS" if r.returncode == 0 else "FAIL", "summary": tail[:300]}
    run.__name__ = mod
    return run


SUITES = {
    "onboarding": onboarding,
    "professor_gold": _slot("professor_gold", "the Professor gold set (E4)"),
    "sources": sources,
    "side_questions": side_questions,
    "injection": injection,
    "cost_latency": cost_latency,  # p1.1 V8: route p95, cost per session, cache hits, same plan on re-runs
    "compaction": _conv("compaction"),  # Part 2 §2.6: records survive 80 turns; chat details; tokens per turn
    "memory": _conv("memory"),  # Part 3 §3.10: updates, time, the four safety rows, across sessions
    "proposals": _conv("proposals"),  # Part 4 §4.3: 12 scenarios, bar 12 of 12
    "changelog": _conv("changelog"),  # Part 4 §4.7.4: 10 scenarios, bar 10 of 10
    "voice": _conv("voice"),  # Part 5 v3 §5.10 T2: 14 confirmation scenarios, bar 14 of 14
}
QUICK = ("injection",)  # plus the harness's own students and events checks, run in evals/__main__.py
