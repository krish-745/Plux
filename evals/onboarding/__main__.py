"""Prototype 1.1 evals, one command:  python -m evals.onboarding [--upload] [--tests] [--only S028,S026]

  E1  the onboarding check reads students better than no check  (evals/onboarding/onboarding_eval.py)
  E2  every onboarded student gets a sound first plan              (same run)
  E3  the onboarding and API contract tests                        (--tests: pytest prototype/api/tests)

Needs the compose `db` service (docker compose -f prototype/compose.yaml up -d db). Runs in its own database
(funda_eval) and a temporary engine store, so it never touches the demo data. No model is called.

Results: evals/out/onboarding_results.json is the record. With --upload and Langfuse keys set (dev only, D015), the run is
also sent to Langfuse as a dataset run of `onboarding-diagnostic` (one item per synthetic student, ids and
numbers only). Without keys, --upload says so and does nothing else.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "onboarding_results.json"
DATASET = "onboarding-diagnostic"


def _git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:
        return "nogit"


def _setup_env() -> None:
    import psycopg

    base = os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5433/funda"
    name = os.environ.get("P1_EVAL_DB", "funda_eval")  # a unique name lets two eval runs go at once
    url = base.rsplit("/", 1)[0] + "/" + name
    with psycopg.connect(base, connect_timeout=3, autocommit=True) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
            c.execute(f'CREATE DATABASE "{name}"')
    os.environ["DATABASE_URL"] = url
    os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix="p2eval-")
    os.environ["LLM_MODEL"] = ""  # no model: the evals measure code, not wording
    os.environ.setdefault("FUNDA_TRACING", "off")  # the app under test never traces; only --upload talks to Langfuse


def run(only: list[str] | None, seed: int = 0) -> dict:
    _setup_env()
    from fastapi.testclient import TestClient

    from experiments.prototype_1_3 import realdata as R
    from prototype.api.main import app

    from evals.onboarding import onboarding_eval as E

    ids = only or R.student_ids(E.STUDENTS)
    rows, t0 = [], time.time()
    with TestClient(app) as client:
        client.post("/api/admin/reset")
        for sid in ids:
            try:
                rows.append(E.run_student(client, sid, seed))
            except AssertionError as e:
                rows.append({"sid": sid, "finished": False, "mapped": True, "questions": 0, "error": str(e)[:300]})
        client.post("/api/admin/reset")  # leave funda_eval as the seed
    summary = E.summarise(rows)
    return {"suite": "onboarding", "git": _git_sha(), "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "seconds": round(time.time() - t0, 1), "summary": summary, "students": rows}


def upload(result: dict) -> str:
    """The run as a Langfuse dataset run: one item per student, scores per item and for the run."""
    os.environ.pop("FUNDA_TRACING", None)
    for k, v in _dotenv().items():
        os.environ.setdefault(k, v)
    from app import tracing

    tracing._state["checked"] = False
    lf = tracing.client()
    if lf is None:
        return f"not uploaded: {tracing.status()[1]}"
    from langfuse import Evaluation

    rows = {r["sid"]: r for r in result["students"]}
    lf.create_dataset(name=DATASET, description="Prototype 1.1 onboarding check and first plan, per synthetic student "
                      "(evals/onboarding). Ids and numbers only.", metadata={"source": "evals/students"})
    for sid, r in rows.items():
        lf.create_dataset_item(dataset_name=DATASET, id=f"p2-{sid}",
                               input={"student": sid, "semester": r.get("semester"), "goal": r.get("goal")},
                               metadata={"synthetic": True})

    def task(*, item, **_):
        r = rows.get(item.input["student"], {})
        return {k: r.get(k) for k in ("finished", "questions", "right", "claims", "e1", "e2", "error")}

    def scores(*, output, **_):
        ev = [Evaluation(name="finished", value=float(bool(output.get("finished")))),
              Evaluation(name="questions", value=float(output.get("questions") or 0))]
        e1, e2 = output.get("e1") or {}, output.get("e2") or {}
        for k in ("tested_rmse_check", "tested_rmse_none", "subject_rmse_check", "subject_rmse_none"):
            if e1.get(k) is not None:
                ev.append(Evaluation(name=k, value=float(e1[k])))
        if e2:
            ev.append(Evaluation(name="fits_hours", value=float(bool(e2.get("fits_hours")))))
            ev.append(Evaluation(name="replanned_passed", value=float(len(e2.get("replanned_passed") or []))))
        return ev

    s = result["summary"]

    def run_scores(**_):
        out = [Evaluation(name=k, value=float(v)) for k, v in s.items()
               if isinstance(v, (int, float)) and not isinstance(v, bool)]
        out.append(Evaluation(name="bars_passed", value=float(sum(s["bars"].values())),
                              comment=f"{sum(s['bars'].values())} of {len(s['bars'])} bars"))
        return out

    res = lf.get_dataset(DATASET).run_experiment(
        name="onboarding", run_name=f"{result['git']}-{result['at'][:16]}", task=task, evaluators=[scores],
        run_evaluators=[run_scores], max_concurrency=4, metadata={"git": result["git"]})
    lf.flush()
    return f"uploaded: {DATASET} run {result['git']} {getattr(res, 'dataset_run_url', '') or ''}".strip()


def _dotenv() -> dict:
    """Langfuse keys from prototype/.env (git-ignored), for --upload only."""
    p = ROOT / "prototype" / ".env"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if k.strip().startswith("LANGFUSE_"):
                    out[k.strip()] = v.strip()
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="python -m evals.onboarding")
    ap.add_argument("--upload", action="store_true", help="send the run to Langfuse (dev only)")
    ap.add_argument("--tests", action="store_true", help="also run the API contract tests (E3)")
    ap.add_argument("--only", help="comma-separated student ids")
    ap.add_argument("--cap", type=int, help="try another question cap for the check (a sweep; default: the app's)")
    ap.add_argument("--subjects", type=int, help="try another number of subjects checked (a sweep; default: the app's)")
    ap.add_argument("--version", type=int, choices=(1, 2),
                    help="onboarding version to run (default: P1_ONBOARDING_V, else 1)")
    ap.add_argument("--out", help="where to write the results (default: evals/out/onboarding_results.json)")
    ap.add_argument("--seed", type=int, default=0, help="seed for the hidden truth and the simulated answers")
    a = ap.parse_args(argv)
    if a.version:
        os.environ["P1_ONBOARDING_V"] = str(a.version)
    from prototype.api import diagnostic

    if a.cap:
        diagnostic.STAGE_A_CAP = a.cap
    if a.subjects:
        diagnostic.MAX_SUBJECTS = a.subjects
    # The check breaks ties between equally useful questions by the draft id, which the app makes at random. Here the
    # ids follow --seed, so the same command asks the same questions and two runs can be compared (eval only).
    import random as _random
    import uuid as _uuid

    from prototype.api import onboarding

    _ids = _random.Random(f"p2-drafts-{a.seed}")
    onboarding.uuid = type("SeededUuid", (), {"uuid4": staticmethod(lambda: _uuid.UUID(int=_ids.getrandbits(128)))})
    result = run(a.only.split(",") if a.only else None, a.seed)
    result.update(version=int(os.environ.get("P1_ONBOARDING_V", "1")), cap=diagnostic.STAGE_A_CAP, subjects=diagnostic.MAX_SUBJECTS, seed=a.seed)
    if a.tests:
        t = subprocess.run([sys.executable, "-m", "pytest", "-q", "prototype/api/tests"], cwd=ROOT,
                           capture_output=True, text=True)
        last = (t.stdout.strip().splitlines() or [""])[-1]
        result["summary"]["bars"]["E3 API and onboarding contract tests pass"] = t.returncode == 0
        result["summary"]["e3_tests"] = last
    out = Path(a.out) if a.out else OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    s = result["summary"]
    print(f"onboarding evals at {result['git']}: {s['finished']}/{s['students']} students, {result['seconds']} s")
    for k, v in s.items():
        if k not in ("bars", "note"):
            print(f"  {k:42} {v}")
    print("bars:")
    for k, v in s["bars"].items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}")
    print(f"  ({s['note']})")
    print(f"written: {out}")
    if a.upload:
        print(upload(result))
    return 0 if all(s["bars"].values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
