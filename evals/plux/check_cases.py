"""The case tier: lint every evals/plux/cases/*.jsonl against the v2 contract (spec.py) and the graph seed.

    PYTHONPATH=. python -m evals.plux.check_cases [file ...]

Exit 0 when every row is valid. Checks: unique ids, each suite's required keys, lane and tool names from spec.py, error
codes from 04c §3, graph ids (card, skill, ids, around.skill) real in kg/seed, and nothing that looks like an email
or a roll number (docs/anonymity.md).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from evals.plux.spec import ERRORS, LANES, SUITES, TOOLS, WRITE_KINDS

CASES = Path(__file__).with_name("cases")
REQUIRED = {
    "claim_validator": ("id", "kind", "sentence"),
    "lanes": ("id", "lane", "message", "script", "expect"),
    "untrusted": ("id", "channel", "lane", "text", "script", "expect"),
    "robustness": ("id", "lane", "message", "script"),
    "side_resume": ("id", "beat", "message", "expect"),
    "tool_choice": ("id", "message", "expect"),
    "disagree": ("id", "message", "expect"),
    "memory_context": ("id", "history", "message", "expect"),
    "consistency": ("id", "journey"),
    "paths": ("id", "text", "context", "path"),
}
FAILS = ("timeout", "rate_limit", "outage", "bad_json")
ID_KEYS = ("card", "skill")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ROLL = re.compile(r"\b\d{2}[A-Z]{2,4}\d{4,5}\b")  # the shape of an institute roll number


def _graph_ids(args: dict) -> list[str]:
    ids = [args[k] for k in ID_KEYS if isinstance(args.get(k), str)]
    ids += [i for i in args.get("ids") or [] if isinstance(i, str)]
    if isinstance(args.get("around"), dict) and isinstance(args["around"].get("skill"), str):
        ids.append(args["around"]["skill"])
    return ids


def check_row(suite: str, row: dict, graph) -> list[str]:
    errs = [f"missing {k}" for k in REQUIRED[suite] if k not in row]
    if "lane" in row and row["lane"] not in LANES:
        errs.append(f"unknown lane {row['lane']!r}")
    steps = list(row.get("script") or [])
    exp = row.get("expect") or {}
    if suite == "tool_choice" and exp.get("tool") is not None:
        steps.append({"tool": exp["tool"], "args": exp.get("args") or {}})
    for s in steps:
        if "tool" in s:
            if s["tool"] not in TOOLS:
                errs.append(f"unknown tool {s['tool']!r}")
            errs += [f"id {i!r} not in the graph" for i in _graph_ids(s.get("args") or {}) if not graph.known(i)]
        elif "raise" in s:
            if s["raise"] not in FAILS:
                errs.append(f"unknown failure {s['raise']!r}")
        elif "text" not in s:
            errs.append(f"a script step needs tool, text or raise: {s}")
    for name, code in (exp.get("tool_errors") or {}).items():
        if name not in TOOLS or code not in ERRORS:
            errs.append(f"bad tool_errors {name}: {code}")
    for k in list(exp.get("no_writes") or []) + list(exp.get("write_status") or {}):
        if k not in WRITE_KINDS:
            errs.append(f"unknown write kind {k!r}")
    if suite == "memory_context" and not exp.get("says_all"):
        errs.append("says_all is empty, so the row would always pass")
    if suite == "disagree" and not all(c.get("any_of") for c in exp.get("concerns") or [{}]):
        errs.append("every concern needs a non-empty any_of")
    if suite == "claim_validator" and row.get("kind") not in ("planted", "good"):
        errs.append("kind must be planted or good")
    text = json.dumps(row, ensure_ascii=False)
    if EMAIL.search(text) or ROLL.search(text):
        errs.append("looks like an email or roll number (docs/anonymity.md)")
    return errs


def check_file(path: Path, graph) -> list[str]:
    suite = path.stem
    if suite not in REQUIRED:
        return [f"{path.name}: no suite named {suite} (spec.SUITES: {', '.join(SUITES)})"]
    errs, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            errs.append(f"{path.name}:{n}: not JSON ({e.msg})")
            continue
        if row.get("id") in seen:
            errs.append(f"{path.name}:{n}: duplicate id {row.get('id')}")
        seen.add(row.get("id"))
        errs += [f"{path.name}:{n} {row.get('id')}: {e}" for e in check_row(suite, row, graph)]
    return errs


def main(argv: list[str] | None = None) -> int:
    from evals.plux.graph import load

    argv = sys.argv[1:] if argv is None else argv
    files = [Path(a) for a in argv] or sorted(CASES.glob("*.jsonl"))
    graph = load()
    errs = [e for f in files for e in check_file(f, graph)]
    for e in errs:
        print(e)
    print(f"check_cases: {len(files)} files, {len(errs)} problems")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
