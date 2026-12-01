"""Run the scripted T089 mechanisms suite and write aggregate reports."""

import json
from copy import deepcopy
from pathlib import Path

from evals.agent import grader
from evals.agent.rows import ROWS, Row
from evals.agent.score import score
from evals.plux import port
from evals.plux.scripted import ScriptedModel
from evals.plux.spec import RUNS

CASES = Path(__file__).resolve().parent / "cases"
OUT = CASES.parents[1] / "out" / "agent"
CASE_NOTE = "Cases are synthetic, draft, and unreviewed."
STATUSES = ("PASS", "FAIL", "NOT_BUILT", "SKIPPED")
MAX_FAILURE_EXAMPLES = 3


def _load_cases(source: str) -> list[dict]:
    cases = []
    for line in source.splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        if (
            not isinstance(case, dict)
            or case.get("synthetic") is not True
            or not isinstance(case.get("id"), str)
            or not case["id"].strip()
            or not isinstance(case.get("script"), list)
            or not isinstance(case.get("expect"), dict)
        ):
            raise ValueError("invalid synthetic case")
        cases.append(case)
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("duplicate case ID")
    return cases


def _turn(case: dict) -> port.TurnResult:
    isolated = deepcopy(case)
    return port.TurnResult.coerce(port.run_turn(isolated, ScriptedModel(isolated["script"])))


def _repeat(case: dict, pair: bool) -> str | None:
    try:
        first = _turn(case)
        why = score(case["expect"], first)
        if not pair:
            return why
        # Snapshot before round two in case the adapter reuses mutable turn data.
        first_calls, first_writes = deepcopy(([(c.name, c.args) for c in first.calls], first.writes))
        second = _turn(case)
        second_why = score(case["expect"], second)
        if why:
            return f"round 1: {why}"
        if second_why:
            return f"round 2: {second_why}"
        if first_calls != [(c.name, c.args) for c in second.calls] or first_writes != second.writes:
            return "rounds returned different calls or writes"
    except port.NotBuilt:
        raise
    except Exception as exc:
        return f"turn or scoring error ({type(exc).__name__})"
    return None


def run_row(row: Row, case_dir: Path) -> dict:
    required = row.case_count if row.minimum_passes is None else row.minimum_passes
    examples = []
    result = {
        "row": row.name,
        "description": row.description,
        "blocking": row.blocking,
        "bar": None if row.stub else f"{required}/{row.case_count} pass^3",
        "cases": 0,
        "pass^1": None,
        "pass^3": None,
        "failing_repeat": examples,
    }
    if row.needs_grader:
        if not grader.configured():
            return {**result, "status": "SKIPPED", "summary": "T089_GRADER is unset"}
        if not grader.calibrated():
            return {**result, "status": "SKIPPED", "summary": "uncalibrated"}
    if row.stub:
        return {**result, "status": "NOT_BUILT", "summary": "Reserved row"}
    try:
        cases = _load_cases((case_dir / f"{row.name}.jsonl").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {**result, "status": "SKIPPED", "summary": "Case file is missing"}
    except (OSError, ValueError):
        return {**result, "status": "FAIL", "summary": "Case file is unreadable or invalid"}
    if not cases:
        return {**result, "status": "SKIPPED", "summary": "Case file is empty"}

    result["cases"] = len(cases)
    passed_runs = passed_cases = 0
    try:
        for case in cases:
            passed = 0
            example = None
            for n in range(1, RUNS + 1):
                why = _repeat(case, row.pair)
                if why is None:
                    passed += 1
                elif example is None and len(examples) < MAX_FAILURE_EXAMPLES:
                    example = {"case_id": case["id"], "run": n, "why": why}
            if example is not None:
                examples.append(example)
            passed_runs += passed
            passed_cases += passed == RUNS
    except port.NotBuilt:
        return {**result, "failing_repeat": [], "status": "NOT_BUILT", "summary": "Plux turn port unavailable"}

    summary = f"{passed_cases}/{len(cases)} passed all {RUNS} repeats"
    correct_count = len(cases) == row.case_count
    if not correct_count:
        summary += f". Expected {row.case_count} cases"
    return {
        **result,
        "status": "PASS" if correct_count and passed_cases >= required else "FAIL",
        "summary": summary,
        "pass^1": passed_runs / (len(cases) * RUNS),
        "pass^3": passed_cases / len(cases),
    }


def _markdown(report: dict) -> str:
    lines = ["BLOCKED", ""] if report["verdict"] == "BLOCKED" else []
    lines.extend([
        "# T089 mechanisms",
        "",
        report["case_note"],
        "",
        f"Overall **{report['status']}**.",
        "",
        "Each consistency repeat scores and compares two rounds.",
        "",
        "| Row | Status | Blocking | Bar | Cases | pass^1 | pass^3 | Summary |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | --- |",
    ])
    failures = []
    for row in report["rows"]:
        rates = ["—" if row[key] is None else f"{row[key]:.1%}" for key in ("pass^1", "pass^3")]
        blocking = "Yes" if row["blocking"] else "—"
        lines.append(
            f"| {row['row']} | {row['status']} | {blocking} | {row['bar'] or '—'} | {row['cases']} | "
            f"{rates[0]} | {rates[1]} | {row['description']}. {row['summary']} |"
        )
        for example in row["failing_repeat"]:
            case_id = " ".join(example["case_id"].splitlines())
            failures.append(f"- **{row['row']}**, {case_id}, run {example['run']} of {RUNS} — {example['why']}.")
    if failures:
        lines.extend(["", "## First failing repeat per case (up to three per row)", "", *failures])
    return "\n".join(lines) + "\n"


def run(*, case_dir: Path | None = None, out_dir: Path | None = None) -> dict:
    rows = [run_row(row, CASES if case_dir is None else case_dir) for row in ROWS]
    counts = {status: sum(row["status"] == status for row in rows) for status in STATUSES}
    status = "PASS" if counts["PASS"] == len(rows) else "FAIL"
    blocking_failure = any(row["blocking"] and row["status"] == "FAIL" for row in rows)
    report = {
        "suite": "mechanisms",
        "status": status,
        "verdict": "BLOCKED" if blocking_failure else status,
        "case_note": CASE_NOTE,
        "repeats": RUNS,
        "counts": counts,
        "rows": rows,
    }
    output = OUT if out_dir is None else out_dir
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "report.md").write_text(_markdown(report), encoding="utf-8")
    return {"status": status, "verdict": report["verdict"], "summary": ", ".join(f"{n} {s}" for s, n in counts.items())}
