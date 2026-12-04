"""The suite registry for `python -m evals` (docs/architecture/prototype-1-1-part5-admin-and-testing.md section E).

A suite is a function returning {"status": PASS | FAIL | SKIP | NOT_BUILT, "summary": str, ...}. Slots that later
workers fill are registered as NOT_BUILT so the quick summary names them instead of hiding them. To fill a slot, replace
its `_slot(...)` line with a real function (or point it at your module's `run()`), and keep the return shape.

`quick` is the fast tier: no model call (LLM_FAKE or no key), no long simulation. Run time is a few seconds
plus the Postgres start of the injection suite.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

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


def qgen(**_) -> dict:
    """Question generation G2, code tier: 20 good items and 8 code-made mutant types, no model call
    (docs/architecture/question-generation/README.md §1, step 1). `python -m evals.qgen --live` is the model tier."""
    from evals.qgen.run import code_tier

    return code_tier()


def retrieval_port(**_) -> dict:
    """Retrieval gold (evals/retrieval_port/README.md): check_gold on the gold files, then the port's hits and leaks at
    the shipped floors against BARS. Needs the compose db with vectors loaded and EMBEDDING_MODEL (one embedding per
    row, about 150, cached after the first run). Not in --quick."""
    env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
    from evals.retrieval_port.run import GOLDS, OFFS

    files = [str(f) for f in GOLDS if f.exists()] + [a for f in OFFS if f.exists() for a in ("--off", str(f))]
    c = subprocess.run([sys.executable, "-m", "evals.retrieval_port.check_gold", *files], cwd=ROOT,
                       capture_output=True, text=True, env=env)
    if "Traceback" in c.stderr:  # no database, say: a SKIP, said plainly
        return {"status": "SKIP", "summary": "check_gold: " + c.stderr.strip().splitlines()[-1][:200]}
    if c.returncode == 1:
        return {"status": "FAIL", "summary": "check_gold: " + " | ".join(c.stdout.strip().splitlines()[:3])[:300]}
    if c.returncode != 0:
        return {"status": "SKIP", "summary": (c.stderr.strip().splitlines() or ["check_gold could not run"])[-1][:200]}
    r = subprocess.run([sys.executable, "-m", "evals.retrieval_port"], cwd=ROOT, capture_output=True, text=True,
                       env=env)
    if r.returncode == 2 or "Traceback" in r.stderr:
        return {"status": "SKIP", "summary": (r.stderr.strip().splitlines() or ["no vectors"])[-1][:200]}
    lines = {ln.split(":", 1)[0]: ln.split(":", 1)[1].strip() for ln in r.stdout.splitlines() if ":" in ln}
    return {"status": "PASS" if r.returncode == 0 else "FAIL",
            "summary": f"shipped {lines.get('shipped', '?')[:160]}; bars {lines.get('bars', '?')[:120]}"}


def invariants(**_) -> dict:
    """R-013 re-run same on every student, R-008 style twins identical, R-051 held-out seal unchanged."""
    from evals.invariants.run import run

    return run()


def label_agreement(**_) -> dict:
    from evals.labels.agreement import run

    return run()


def metamorphic(*, detailed=False, **_) -> dict:
    """R-050: each lever moves the plan the right way, on every dev student (about 7 minutes)."""
    from evals.metamorphic.run import run, run_suite

    return run_suite() if detailed else run()


def plux(*, detailed=False, **_) -> dict:
    """T042: the v2 agent's ten suites. NOT_BUILT is never PASS: with nothing built and nothing passing it says so."""
    if detailed:
        from evals.plux.run import SUITES as PLUX_SUITES
        from evals.plux.run import run_suite

        rows = [run_suite(name, live=False) for name in PLUX_SUITES]
        status = "FAIL" if any(row["status"] == "FAIL" for row in rows) else (
            "PASS" if all(row["status"] == "PASS" for row in rows) else "NOT_BUILT"
        )
        summary = ", ".join(f"{row['suite']}={row['status']}" for row in rows)
        return {"status": status, "summary": summary, "rows": rows}
    res = _conv("plux")()
    if res["status"] == "PASS" and "not_built" in res["summary"] and "pass" not in res["summary"].replace("not_built", ""):
        res["status"] = "NOT_BUILT"
    return res


def mechanisms(*, detailed=False, **_) -> dict:
    """T089: the scripted agent mechanisms suite (evals/agent). NOT_BUILT and SKIPPED rows are never green."""
    from evals.agent.run import run

    if detailed:
        with TemporaryDirectory(prefix="funda-mechanisms-") as directory:
            output = Path(directory)
            result = run(out_dir=output)
            report = json.loads((output / "report.json").read_text(encoding="utf-8"))
        return {**result, "rows": report["rows"]}
    return run()


def ps_bundle(**_) -> dict:
    from evals.ps_bundle.run import run

    return run()


def profile_coverage(**_) -> dict:
    """T185 coverage of visible synthetic profiles and approved development expectations."""
    from evals.students.coverage import run

    return run()


def profile_pii(**_) -> dict:
    """T185 PII and path scan over the published synthetic profiles and distress transcript."""
    from evals.students.pii_scan import run

    return run()


def _plux(name: str):
    def run(**_) -> dict:
        from evals.plux.run import run as run_plux

        return run_plux(name)
    return run


SUITES = {
    "label_agreement": label_agreement,
    "invariants": invariants,
    "metamorphic": metamorphic,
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
    "qgen": qgen,  # question generation G2 code tier: good items pass, code mutants caught 100%
    "retrieval_port": retrieval_port,  # retrieval gold: hits at 3, pool recall, leaks at the shipped floors
    "copilot": _conv("copilot"),  # Part 9 §9.7 V-copilot: 20 cases, moves 11 of 12, changes 4 of 4, hostile 4 of 4
    "routing": _conv("routing"),  # V-routing: 38 code rows; plan questions never sent to the notes (2026-11-30)
    "plux": plux,  # T042: the v2 agent's ten suites (04c, 04i); NOT_BUILT until v2 wires evals/plux/port.py
    "mechanisms": mechanisms,  # T089: scripted agent mechanisms; a blocking failure exits 2, NOT_BUILT is not a pass
    "ps_bundle": ps_bundle,
    "context_scope": _conv("context_scope"),  # a question open: plan/progress asks answered, never the answer leaked
    "profile_coverage": profile_coverage,
    "profile_pii": profile_pii,
    "plux_paths": _plux("paths"),
    "plux_side": _plux("side"),
    "plux_tools": _plux("tools"),
    "plux_claims": _plux("claims"),
    "plux_why": _plux("why"),
    "plux_guard": _plux("guard"),
    "plux_memory": _plux("memory"),
}
QUICK = ("injection", "qgen", "profile_coverage", "profile_pii")  # plus students and events checks
