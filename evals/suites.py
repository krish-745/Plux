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


def onboarding(**_) -> dict:
    """E1-E3. Needs the compose `db` service. No model is called. Not in --quick (it builds its own database)."""
    r = subprocess.run([sys.executable, "-m", "evals.onboarding"], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
    return {"status": "PASS" if r.returncode == 0 else "FAIL", "summary": tail[:200]}


def injection(**_) -> dict:
    from evals.injection import run as inj

    return inj.run_suite()


SUITES = {
    "onboarding": onboarding,
    "professor_gold": _slot("professor_gold", "the Professor gold set (E4)"),
    "sources": _slot("sources", "the sources check (E7)"),
    "side_questions": _slot("side_questions", "side questions (E6)"),
    "injection": injection,
}
QUICK = ("injection",)  # plus the harness's own students and events checks, run in evals/__main__.py
