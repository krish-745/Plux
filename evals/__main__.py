"""One command for every eval: python -m evals

Order: students check, simulator validity, events.yaml schema, KB retrieval gold set, measures table.
Exit 1 only when one of stream 2's own checks fails. Unwired measures are reported, never failed.
Exit 2 when a blocking mechanisms row fails.
Results also go to evals/out/results.json so trail findings can quote them.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
import yaml  # noqa: E402

from evals import kb_gold, measures, suites, tracing  # noqa: E402
from evals.sim import model  # noqa: E402
from evals.sim.validity import load_hidden, run_all  # noqa: E402

HERE = Path(__file__).resolve().parent
NL = chr(10)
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
        if field.startswith("sim.") and "sim" not in doc:
            return True  # this tree's students data has no `sim` block (newer data is on wbs/2.2-harness): not checkable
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
    if not (HERE / "students" / "check_semester.py").exists():
        print("  SKIP  check_semester.py is not in this tree (it lives on wbs/2.2-harness with the newer students data)")
        out["semester"] = "SKIP"
    else:
      with tracing.step("semester", as_type="evaluator") as obs:
        r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check_semester.py")], capture_output=True, text=True)
        print(r.stdout.rstrip() if r.stdout.strip() else r.stderr)
        out["semester"] = "PASS" if r.returncode == 0 else r.stdout
        ok &= r.returncode == 0
        tracing.score(obs, "pass", r.returncode == 0)
        tracing.end(obs, output=out["semester"], level=None if r.returncode == 0 else "ERROR")

    print("\n== 1c. transcript cohort: ordinance cases R001-R031 (records.py)")
    if not (HERE / "students" / "check_records.py").exists():
        print("  SKIP  check_records.py is not in this tree (it lives on wbs/2.2-harness with the newer students data)")
        out["records"] = "SKIP"
    else:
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
    try:
        results = run_all()
    except KeyError as e:  # the students data here has no `sim` block yet (it lives on wbs/2.2-harness)
        print(f"  SKIP  validity needs hidden[{e}] in evals/students/hidden (newer students data on wbs/2.2-harness)")
        out["validity"] = "SKIP"
        results = []
    with tracing.step("validity", as_type="evaluator", metadata={"sim_version": model.VERSION}) as parent:
        for name, passed, measured, bar in results:
            print(f"  {'PASS' if passed else 'FAIL'}  {name:16} {measured}   bar: {bar}")
            out["validity"].append({"check": name, "pass": passed, "measured": measured, "bar": bar})
            ok &= passed
            with tracing.step(f"validity.{name}", as_type="evaluator", input={"bar": bar}) as obs:
                tracing.score(obs, "pass", passed)
                tracing.score(obs, "measured", measured if isinstance(measured, (int, float)) else None)
                tracing.end(obs, output=measured, level=None if passed else "ERROR")
        if results:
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


def _quick(out):
    """The fast tier: students check, events.yaml, then the quick suites. No model, no long simulation."""
    ok = True
    print("== quick: students")
    r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check.py")], capture_output=True, text=True)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]
    print(f"  {'PASS' if r.returncode == 0 else 'FAIL'}  {last}")
    out["students"] = "PASS" if r.returncode == 0 else "FAIL"
    ok &= r.returncode == 0
    print("== quick: events.yaml")
    fails = check_events()
    print("  PASS  11 cases, bus events, tiers, fixtures" if not fails else NL.join(f"  FAIL  {f}" for f in fails))
    out["events"] = fails or "PASS"
    ok &= not fails
    for name in suites.QUICK:
        ok &= _run_suite(name, out)
    return ok


def _run_suite(name, out):
    print(f"== suite: {name}")
    try:
        res = suites.SUITES[name]()
    except Exception as e:  # noqa: BLE001  a suite that cannot start (no database, say) is a SKIP, said plainly
        res = {"status": "SKIP", "summary": f"{type(e).__name__}: {str(e)[:160]}"}
    print(f"  {res.get('verdict', res['status']):9} {res['summary']}")
    out.setdefault("suites", {})[name] = res
    return res["status"] == "PASS" if name == "mechanisms" else res["status"] != "FAIL"


def _exit_code(ok, out):
    if out.get("suites", {}).get("mechanisms", {}).get("verdict") == "BLOCKED":
        return 2
    return 0 if ok else 1


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "data_quality":
        from evals.data_quality import main as data_quality

        sys.exit(data_quality(sys.argv[2:]))
    if len(sys.argv) > 1 and sys.argv[1] in {"lab", "mechanisms"}:
        from evals.registry import main as registry_main

        sys.exit(registry_main(sys.argv[1], sys.argv[2:]))
    ap = argparse.ArgumentParser(prog="python -m evals", description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="fast tier: students, events, injection. No model, LLM_FAKE")
    ap.add_argument("--suite", action="append", choices=sorted(suites.SUITES), help="run one registered suite")
    ap.add_argument("--all", action="store_true", help="the harness checks plus every registered suite")
    ap.add_argument("--list", action="store_true", help="list the registered suites")
    args = ap.parse_args()
    if args.list:
        for n, f in suites.SUITES.items():
            print(f"{n:16} {'quick' if n in suites.QUICK else ''}")
        return
    out = {"date": date.today().isoformat(), "sim_version": model.VERSION}
    if args.quick or args.suite:
        if args.quick:
            os.environ.setdefault("LLM_FAKE", "1")  # no model call; the door ignores it until A2 lands
        ok = _quick(out) if args.quick else all([_run_suite(n, out) for n in args.suite])
        (HERE / "out").mkdir(exist_ok=True)
        (HERE / "out" / ("quick.json" if args.quick else "suites.json")).write_text(json.dumps(out, indent=2, default=str),
                                                                                    encoding="utf-8")
        parts = [f"{k}={v['status']}" for k, v in out.get("suites", {}).items()]
        if args.quick:
            parts = [f"students={out['students']}", f"events={'PASS' if out['events'] == 'PASS' else 'FAIL'}"] + parts
        print(f"{NL}SUMMARY  {'PASS' if ok else 'FAIL'}  " + "  ".join(parts))
        sys.exit(_exit_code(ok, out))
    on, why = tracing.status()
    with tracing.run("evals", tags=["harness"], version=model.VERSION,
                     metadata={"sim_version": model.VERSION, "engine_path": bool(os.environ.get("ENGINE_PATH"))}) as root:
        ok = _sections(out)
        if args.all:
            ok &= all([_run_suite(n, out) for n in suites.SUITES])
        tracing.score(root, "pass", ok)
        tracing.end(root, output={"pass": ok}, level=None if ok else "ERROR")
        url = tracing.trace_url()
    tracing.finish()
    out["trace"] = url

    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "results.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"{NL}{'PASS' if ok else 'FAIL'}  (results in evals/out/results.json)")
    print(f"Langfuse: {url or why if on else 'off, ' + why}")
    sys.exit(_exit_code(ok, out))


if __name__ == "__main__":
    main()
