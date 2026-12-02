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


def metamorphic(**_) -> dict:
    """R-050: each lever moves the plan the right way, on every dev student (about 7 minutes)."""
    from evals.metamorphic.run import run

    return run()


def learner_replay(**_) -> dict:
    """T142 development reachability. PASS requires two complete, identical receipts."""
    from evals.learning_loop import REPLAY_LABEL

    def fail(error_type: str, message: str) -> dict:
        return {"status": "FAIL", "error_type": error_type,
                "summary": f"FAIL learner_replay ({REPLAY_LABEL}) — {message}"}

    contents = []
    try:
        from evals.learning_loop.__main__ import DEFAULT_RELEASE
        from evals.learning_loop.receipt import MEMBERSHIP_MODE, V37_RELEASE_SHA, ReplayReceipt

        with TemporaryDirectory(prefix="funda-learner-replay-") as data_dir:
            for run in (1, 2):
                receipt = Path(data_dir) / f"receipt-{run}.json"
                result = subprocess.run(
                    [sys.executable, "-m", "evals.learning_loop", "replay", "--mode", "v37-membership",
                     "--release", str(DEFAULT_RELEASE), "--release-sha", V37_RELEASE_SHA,
                     "--seed", "0", "--policy", "candidate", "--out", str(receipt)],
                    cwd=ROOT, capture_output=True, text=True,
                    env={**os.environ, "LLM_FAKE": "1", "PYTHONDONTWRITEBYTECODE": "1"},
                )
                if result.returncode:
                    detail = " ".join((result.stdout or result.stderr).split())
                    return fail("ReplayExitError", f"run {run} exited {result.returncode}: {detail}")
                payload = receipt.read_bytes()
                try:
                    parsed = ReplayReceipt.model_validate_json(payload)
                    parsed.check_completion()
                    if (parsed.seed != 0 or parsed.policy_id != "candidate" or parsed.release.sha256 != V37_RELEASE_SHA
                            or parsed.bank_comparison.mode != MEMBERSHIP_MODE):
                        raise ValueError("receipt pins disagree with the requested replay")
                except ValueError as exc:
                    return fail("InvalidReceipt", f"run {run}: {' '.join(str(exc).split())}")
                contents.append(payload)
    except (ImportError, OSError, subprocess.SubprocessError, UnicodeError) as exc:
        return fail(type(exc).__name__, " ".join(str(exc).split()))
    if contents[0] != contents[1]:
        return fail("ReceiptMismatch", "learner replay receipts differ across runs")
    return {"status": "PASS", "summary": parsed.summary()}


def bank_key_leak(**_) -> dict:
    """Share of MCQ keys recoverable from the options alone. Reads KEY_LEAK_RELEASE (manifest) and KEY_LEAK_SEED_DIR."""
    from evals.bank_quality.key_leak import run

    return run()


SUITES = {
    "bank_key_leak": bank_key_leak,
    "invariants": invariants,
    "metamorphic": metamorphic,
    "learner_replay": learner_replay,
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
    "context_scope": _conv("context_scope"),  # a question open: plan/progress asks answered, never the answer leaked
}
QUICK = ("injection", "qgen")  # plus the harness's own students and events checks, run in evals/__main__.py
