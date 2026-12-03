"""Collect and score T194 suggestions from an exact Git ref."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from .checks import rating_sheet, relevance, summarize

ROOT = Path(__file__).resolve().parents[2]
PRODUCER = "prototype/api/todos.py"
ADMIN = "postgresql://funda:funda@127.0.0.1:5443/funda"


def git(*args):
    return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=ROOT, text=True).strip()


def execute(sha, args):
    admin = os.environ.get("P1_TEST_DB_ADMIN", ADMIN)
    parsed = urlsplit(admin)
    if (parsed.scheme, parsed.hostname, parsed.port, parsed.path, parsed.query) != (
        "postgresql", "127.0.0.1", 5443, "/funda", "",
    ):
        raise ValueError("T194 requires the disposable evals Postgres at 127.0.0.1:5443/funda")
    database = f"funda_test_evals_v30_{uuid.uuid4().hex[:12]}"
    with tempfile.TemporaryDirectory(prefix="t194-") as scratch:
        tmp = Path(scratch)
        target = tmp / "engine"
        git("worktree", "add", "--detach", str(target), sha)
        try:
            env = {
                "PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(target), "PYTHONDONTWRITEBYTECODE": "1",
                "P1_DATA_DIR": str(tmp / "data"), "P1_TODOS": "demo", "P1_JOBS_WORKER": "0",
                "DATABASE_URL": urlunsplit(parsed._replace(path=f"/{database}")),
                "P1_TEST_DB": database,
                "LLM_FAKE": "1", "LLM_MODEL": "", "EMBEDDING_MODEL": "", "FUNDA_TRACING": "off",
            }
            config = tmp / "settings.json"
            result = tmp / "result.json"
            config.write_text(json.dumps({
                "admin": admin, "database": database, "tmp": scratch, "result": str(result),
                "profiles": str(ROOT / "evals" / "students"), "as_of": args.as_of.isoformat(),
                "catalog": str(args.catalog.resolve()) if args.catalog else None,
            }))
            # Match prototype/api/Dockerfile's setup using the pinned image input.
            aliases = target / "experiments/prototype_1_3/data/real/course_alias.json"
            aliases.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(target / "prototype/api/seed/course_alias.json", aliases)
            subprocess.run([sys.executable, str(Path(__file__).with_name("_engine.py")), str(config)],
                           cwd=target, env=env, check=True)
            return json.loads(result.read_text())
        finally:
            git("worktree", "remove", "--force", str(target))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-ref", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date(2026, 12, 3))
    parser.add_argument("--mode", choices=("demo", "release"), default="release")
    parser.add_argument("--catalog", type=Path, help="Verified dated rows in p1_todo_sources JSON shape")
    parser.add_argument("--ratings", type=Path, help="Completed human rating sheet from the same run")
    args = parser.parse_args(argv)
    sheet = args.out.with_suffix(".ratings.csv")
    if args.ratings and args.ratings.resolve() in {sheet.resolve(), args.out.resolve()}:
        parser.error("--ratings must be a separate file from the output artifacts")
    report = {
        "mode": args.mode, "as_of": args.as_of.isoformat(), "target": 50,
        "label": "DEMO DATA, not a T194 pass" if args.mode == "demo" else "T194 release evaluation",
    }
    cases = []
    try:
        sha = git("rev-parse", "--verify", "--end-of-options", f"{args.engine_ref}^{{commit}}")
        report["engine_sha"] = sha
        if not git("ls-tree", sha, PRODUCER):
            report.update(status="NOT_BUILT", reason=f"{PRODUCER} missing at requested ref")
        else:
            evidence = execute(sha, args)
            cases, _, samples = evidence[args.mode]
            release, observed_release, release_samples = evidence["release"]
            rating = relevance(cases, args.ratings)
            summary = summarize(cases, observed_release, evidence["isolation"]["status"], rating, samples)
            if args.mode == "demo" and summary["status"] == "PASS":
                summary["status"] = "BLOCKED"
            report.update(
                **summary, population=evidence["population"], cases=cases, sample=samples,
                catalogue_rows=evidence["catalogue_rows"], catalogue_demo_rows=evidence["catalogue_demo_rows"],
                demo_selected=len(evidence["demo"][0]), release_selected=len(release),
                release_sample=release_samples, isolation=evidence["isolation"],
            )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        report.update(status="ERROR", reason=f"{type(exc).__name__}: {exc}")
    report.setdefault("relevance", {"status": "BLOCKED: awaiting human ratings", "rated": 0, "mean": None})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rating_sheet(cases, sheet)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"{report['status']} | {report['label']} | {report.get('selected', 0)}/50 | {report['relevance']['status']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
