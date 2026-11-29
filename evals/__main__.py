"""One command for every eval: python -m evals

Order: students check, simulator validity, events.yaml schema, KB retrieval gold set, measures table.
Exit 1 only when one of stream 2's own checks fails. Unwired measures are reported, never failed.
Results also go to evals/out/results.json so trail findings can quote them.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
import yaml  # noqa: E402

from evals import kb_gold, measures, tracing  # noqa: E402
from evals.sim import model  # noqa: E402
from evals.sim.validity import load_hidden, run_all  # noqa: E402

HERE = Path(__file__).resolve().parent
TIERS = {0, 1, 2, 3}
BUS = {"evidence_recorded", "mastery_changed", "goal_changed", "constraint_added", "hours_changed", "grade_entered",
       "step_skipped", "session_ended", "exam_near", "kb_changed", "review_due"}  # D009 section 2


OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b, ">": lambda a, b: a > b,
       "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def _get(doc, dotted):
    for key in dotted.split("."):
        doc = doc[key]
    return doc


def _must_holds(sid, must):
    """A fixture's claim, checked against its files: an edge-case tag, or a field compared to a value."""
    if not must:
        return False
    sdir = HERE / "students"
    hidden = yaml.safe_load((sdir / "hidden" / f"{sid}.yaml").read_text(encoding="utf-8"))
    if "edge" in must:
        return must["edge"] in {e["case"] for e in hidden["meta"].get("edge_cases") or []}
    if "hidden" in must:
        doc, field = hidden, must["hidden"]
    else:
        vis = sdir / ("named" if sid.startswith("N") else "profiles") / f"{sid}.yaml"
        doc, field = yaml.safe_load(vis.read_text(encoding="utf-8")), must["visible"]
    try:
        return OPS[must["op"]](_get(doc, field), must["value"])
    except (KeyError, TypeError):
        return False


def check_events():
    """events.yaml: all 11 ADP cases, known bus events and tiers, fixtures that exist."""
    ev = yaml.safe_load((HERE / "events.yaml").read_text(encoding="utf-8"))
    fails = []
    ids = [c["id"] for c in ev["cases"]]
    if ids != [f"ADP-{i:02d}" for i in range(1, 12)]:
        fails.append(f"cases must be ADP-01..ADP-11 in order, got {ids}")
    students = {p.stem for p in (HERE / "students" / "hidden").glob("*.yaml")}
    for c in ev["cases"]:
        if not set(c["trigger"]["bus"]) <= BUS:
            fails.append(f"{c['id']}: unknown bus event {set(c['trigger']['bus']) - BUS}")
        if c["fixture"]["student"] not in students:
            fails.append(f"{c['id']}: fixture {c['fixture']['student']} does not exist")
        if not c["expect"] or any(e["tier"] not in TIERS or not e.get("change") for e in c["expect"]):
            fails.append(f"{c['id']}: every expect entry needs a change and a tier 0-3")
        if any(e.get("tier_source") not in ("PRD", "proposed") for e in c["expect"]):
            fails.append(f"{c['id']}: every expect entry needs tier_source PRD or proposed")
        sid = c["fixture"]["student"]
        if sid in students and not _must_holds(sid, c["fixture"].get("must")):
            fails.append(f"{c['id']}: fixture {sid} does not meet must {c['fixture'].get('must')}")
    if not set(ev["other_bus_events"]) <= BUS:
        fails.append("other_bus_events names an unknown bus event")
    return fails


def _sections(out):
    """The four checks. Each is one evaluator observation in Langfuse when tracing is on."""
    ok = True

    print("== 1. students")
    with tracing.step("students", as_type="evaluator") as obs:
        r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check.py")], capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr)
        out["students"] = "PASS" if r.returncode == 0 else r.stdout
        ok &= r.returncode == 0
        tracing.score(obs, "pass", r.returncode == 0)
        tracing.end(obs, output=out["students"], level=None if r.returncode == 0 else "ERROR")

    print("\n== 1b. layer 4: what students type, one semester of events (semester.py)")
    with tracing.step("semester", as_type="evaluator") as obs:
        r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check_semester.py")], capture_output=True, text=True)
        print(r.stdout.rstrip() if r.stdout.strip() else r.stderr)
        out["semester"] = "PASS" if r.returncode == 0 else r.stdout
        ok &= r.returncode == 0
        tracing.score(obs, "pass", r.returncode == 0)
        tracing.end(obs, output=out["semester"], level=None if r.returncode == 0 else "ERROR")

    print("\n== 1c. transcript cohort: ordinance cases R001-R031 (records.py)")
    with tracing.step("records", as_type="evaluator") as obs:
        r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check_records.py")], capture_output=True, text=True)
        print(r.stdout.rstrip() if r.stdout.strip() else r.stderr)
        out["records"] = "PASS" if r.returncode == 0 else r.stdout
        ok &= r.returncode == 0
        tracing.score(obs, "pass", r.returncode == 0)
        tracing.end(obs, output=out["records"], level=None if r.returncode == 0 else "ERROR")

    print("\n== 1d. cohort 150: new dev students beside the frozen 63 (cohort150.py, T037 step 1)")
    with tracing.step("cohort150", as_type="evaluator") as obs:
        r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check_cohort150.py")], capture_output=True, text=True)
        print(r.stdout.rstrip() if r.stdout.strip() else r.stderr)
        out["cohort150"] = "PASS" if r.returncode == 0 else r.stdout
        ok &= r.returncode == 0
        tracing.score(obs, "pass", r.returncode == 0)
        tracing.end(obs, output=out["cohort150"], level=None if r.returncode == 0 else "ERROR")

    print("\n== 2. simulator validity (X00)")
    out["validity"] = []
    with tracing.step("validity", as_type="evaluator", metadata={"sim_version": model.VERSION}) as parent:
        for name, passed, measured, bar in run_all():
            print(f"  {'PASS' if passed else 'FAIL'}  {name:16} {measured}   bar: {bar}")
            out["validity"].append({"check": name, "pass": passed, "measured": measured, "bar": bar})
            ok &= passed
            with tracing.step(f"validity.{name}", as_type="evaluator", input={"bar": bar}) as obs:
                tracing.score(obs, "pass", passed)
                tracing.score(obs, "measured", measured if isinstance(measured, (int, float)) else None)
                tracing.end(obs, output=measured, level=None if passed else "ERROR")
        tracing.score(parent, "pass", all(v["pass"] for v in out["validity"]))

    print("\n== 3. events.yaml")
    with tracing.step("events", as_type="evaluator") as obs:
        fails = check_events()
        print("  PASS  11 cases, bus events, tiers, tier sources, fixtures and their must predicates" if not fails else "\n".join(f"  FAIL  {f}" for f in fails))
        out["events"] = fails or "PASS"
        ok &= not fails
        tracing.score(obs, "pass", not fails)
        tracing.end(obs, output=out["events"], level="ERROR" if fails else None)

    print("\n== 3b. KB retrieval gold set (evals/kb/gold, T012)")
    with tracing.step("kb_gold", as_type="evaluator") as obs:
        fails, summary = kb_gold.check()
        if fails is None:
            print(f"  SKIP  {summary}")
            out["kb_gold"] = "SKIP"
        else:
            print(f"  {'PASS' if not fails else 'FAIL'}  {summary['rows']} rows, {summary['scored_by_retrieval_eval']}"
                  f" scored by kb.eval.retrieval_eval, {summary['need_scorer']} need stream 4's scorer")
            for f in fails:
                print(f"  FAIL  {f}")
            out["kb_gold"] = {"pass": not fails, "fails": fails, **summary}
            ok &= not fails
            tracing.score(obs, "pass", not fails)
        tracing.end(obs, output=out["kb_gold"], level="ERROR" if fails else None)

    print("\n== 4. measures (docs/product/measures-risks-decisions.md 13)")
    with tracing.step("measures", as_type="evaluator") as parent:
        rows = measures.table(load_hidden())
        for row in rows:
            print(f"  {row['id']}  {row['measure'][:48]:48}  target {row['target']:8}  {row['status']}")
            wired = row.get("value") is not None
            with tracing.step(f"measure.{row['id']}", as_type="evaluator", input={"target": row["target"]},
                              metadata={"measure": row["measure"]}) as obs:
                tracing.score(obs, "value", row["value"] if isinstance(row.get("value"), (int, float)) else None)
                tracing.score(obs, "wired", wired, comment=None if wired else str(row["status"]))
                tracing.end(obs, output=row.get("value") if wired else row["status"])
        out["measures"] = rows
        tracing.score(parent, "wired_count", sum(r.get("value") is not None for r in rows))
    return ok


def main():
    out = {"date": date.today().isoformat(), "sim_version": model.VERSION}
    on, why = tracing.status()
    with tracing.run("evals", tags=["harness"], version=model.VERSION,
                     metadata={"sim_version": model.VERSION, "engine_path": bool(os.environ.get("ENGINE_PATH"))}) as root:
        ok = _sections(out)
        tracing.score(root, "pass", ok)
        tracing.end(root, output={"pass": ok}, level=None if ok else "ERROR")
        url = tracing.trace_url()
    tracing.finish()
    out["trace"] = url

    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "results.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\n{'PASS' if ok else 'FAIL'}  (results in evals/out/results.json)")
    print(f"Langfuse: {url or why if on else 'off, ' + why}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
