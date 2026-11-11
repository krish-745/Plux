"""One command for every eval: python -m evals

Order: students check, simulator validity, events.yaml schema, measures table.
Exit 1 only when one of stream 2's own checks fails. Unwired measures are reported, never failed.
Results also go to evals/out/results.json so trail findings can quote them.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
import yaml  # noqa: E402

from evals import measures  # noqa: E402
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


def main():
    ok = True
    out = {"date": date.today().isoformat(), "sim_version": model.VERSION}

    print("== 1. students")
    r = subprocess.run([sys.executable, "-B", str(HERE / "students" / "check.py")], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr)
    out["students"] = "PASS" if r.returncode == 0 else r.stdout
    ok &= r.returncode == 0

    print("\n== 2. simulator validity (X00)")
    out["validity"] = []
    for name, passed, measured, bar in run_all():
        print(f"  {'PASS' if passed else 'FAIL'}  {name:16} {measured}   bar: {bar}")
        out["validity"].append({"check": name, "pass": passed, "measured": measured, "bar": bar})
        ok &= passed

    print("\n== 3. events.yaml")
    fails = check_events()
    print("  PASS  11 cases, bus events, tiers, tier sources, fixtures and their must predicates" if not fails else "\n".join(f"  FAIL  {f}" for f in fails))
    out["events"] = fails or "PASS"
    ok &= not fails

    print("\n== 4. measures (docs/product/measures-risks-decisions.md 13)")
    rows = measures.table(load_hidden())
    for row in rows:
        print(f"  {row['id']}  {row['measure'][:48]:48}  target {row['target']:8}  {row['status']}")
    out["measures"] = rows

    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "results.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\n{'PASS' if ok else 'FAIL'}  (results in evals/out/results.json)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
