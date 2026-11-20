"""Score a goal and rule parser against the layer-4 gold (evals/students/hidden/parse/).

    ENGINE_PATH=<checkout of wbs/5.1-research> python -m evals.parse_eval            # the app's keyword parser
    ENGINE_PATH=... python -m evals.parse_eval --target app_seed                       # against the app's sample ids

The gold holds harness-level intent. `expected_for` passes it through a target's row in
evals/students/catalogues.yaml; `score` compares one parse with that. Spans marked `contested` (study hours
read as a class-hours cap) are counted on their own and left out of rule precision, so one open question
doesn't hide everything else. Results go to evals/out/parse_eval.json.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import types
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
STUDENTS = HERE / "students"
sys.path.insert(0, str(STUDENTS))
sys.dont_write_bytecode = True
import semester as L4  # noqa: E402


def target(name: str) -> dict:
    return yaml.safe_load((STUDENTS / "catalogues.yaml").read_text(encoding="utf-8"))["targets"][name]


def _map(table, x):
    return x if table == "identity" else (table or {}).get(x)


def expected_for(gold: dict, tgt: dict) -> dict:
    """What a correct parser for this target returns for this message."""
    g = gold["goal"]
    ids = sorted({i for t in g["goal_types"] if (i := _map(tgt.get("goals"), t))})
    rules, unexpressible = set(), 0
    for r in gold["rules"]:
        if "course_code" in r:
            code = _map(tgt.get("courses"), r["course_code"])
            if code is None:
                unexpressible += 1
                continue
            r = r | {"course_code": code}
        rules.add(tuple(sorted(r.items())))
    if g["expect"] == "clarify":
        status, why = "clarify", g["clarify_reason"]
    elif not ids:
        status, why = "clarify", "no goal in this target"
    elif len(ids) > 3:
        status, why = "clarify", "too_many_goals"
    else:
        status, why = "spec", None
    contested = [int(n) for nr in gold.get("not_rules", []) if nr.get("contested")
                 for n in re.findall(r"\d+", nr["span"])]
    return {"status": status, "reason": why, "goal_ids": ids, "horizon_terms": g["horizon_terms"],
            "preferred_formats": sorted(g["preferred_formats"]), "rules": rules, "unexpressible_rules": unexpressible,
            "contested_values": contested, "must_not_echo": gold.get("must_not_echo", [])}


def score(parsed: dict, exp: dict) -> dict:
    """parsed: {status, goal_ids, horizon_terms, preferred_formats, rules: set of tuples, text_out}."""
    # rules count only where a plan is expected: when the parser should ask, the app never reads the rules
    got_rules = set(parsed["rules"]) if exp["status"] == "spec" else set()
    exp = exp | {"rules": exp["rules"] if exp["status"] == "spec" else set()}
    contested_hit = {r for r in got_rules if dict(r).get("kind") == "max_weekly_hours"
                     and dict(r).get("value") in exp["contested_values"]}
    got_rules -= contested_hit
    out = {
        "status_ok": parsed["status"] == exp["status"],
        "goals_ok": parsed["status"] == exp["status"] and (exp["status"] == "clarify" or parsed["goal_ids"] == exp["goal_ids"]),
        "horizon_ok": None if exp["status"] != "spec" or exp["horizon_terms"] is None
        else parsed.get("horizon_terms") == exp["horizon_terms"],
        "formats_ok": None if exp["status"] != "spec" else parsed.get("preferred_formats", []) == exp["preferred_formats"],
        "rules_tp": len(got_rules & exp["rules"]),
        "rules_fp": len(got_rules - exp["rules"]),
        "rules_fn": len(exp["rules"] - got_rules),
        "contested_hit": bool(contested_hit),
        "echoed_unknown": any(c in parsed.get("text_out", "") for c in exp["must_not_echo"]),
    }
    out["exact"] = out["goals_ok"] and out["horizon_ok"] is not False and out["formats_ok"] is not False \
        and not out["rules_fp"] and not out["rules_fn"]
    return out


def golds() -> list[tuple[str, str, dict]]:
    """(id, message, gold) for every student and probe."""
    out = []
    for f in sorted((STUDENTS / "text").glob("[NS]*.yaml")):
        msg = yaml.safe_load(f.read_text(encoding="utf-8"))["message"]
        out.append((f.stem, msg, yaml.safe_load((STUDENTS / "hidden" / "parse" / f.name).read_text(encoding="utf-8"))))
    vp = yaml.safe_load((STUDENTS / "text" / "probes.yaml").read_text(encoding="utf-8"))["probes"]
    hp = yaml.safe_load((STUDENTS / "hidden" / "parse" / "probes.yaml").read_text(encoding="utf-8"))["probes"]
    out += [(v["id"], v["message"], h) for v, h in zip(vp, hp)]
    return out


# ---- the app's keyword parser (no LLM, no keys) ----


def app_keyword_parser(engine_path: str, tgt_name: str):
    """Import app/llm/parse.py from ENGINE_PATH without its database layer, and build its Catalogue by hand."""
    sys.path.insert(0, engine_path)
    if "app.graph.store" not in sys.modules:  # parse.py imports GraphStore only for a type and from_graph
        stub = types.ModuleType("app.graph.store")
        stub.GraphStore = object
        sys.modules["app.graph.store"] = stub
    from app.llm import parse as P  # type: ignore

    rows = [r for r in csv.DictReader(io.StringIO(
        "\n".join(x for x in (Path(engine_path) / "seed" / "goal.csv").read_text(encoding="utf-8").splitlines()
                  if not x.startswith("#"))))]
    goals = {r["id"]: r["name"] for r in rows}
    terms = {r["id"]: [P._norm(x) for x in [r["name"], *[a for a in r["aliases"].split(";") if a.strip()]]] for r in rows}
    if tgt_name == "app_seed":
        courses = {r["code"]: r["title"] for r in csv.DictReader(io.StringIO("\n".join(
            x for x in (Path(engine_path) / "seed" / "course.csv").read_text(encoding="utf-8").splitlines()
            if not x.startswith("#"))))}
    else:
        courses = L4.catalogue()
    cat = P.Catalogue(goals=goals, skills={}, courses=courses, goal_terms=terms)

    def run(text: str) -> dict:
        if P.unknown_course_mentions(text, cat):  # the guard parse_goal runs first
            return {"status": "clarify", "goal_ids": [], "rules": set(), "text_out": ""}
        g = P.keyword_goal(text, cat)
        if g.goal is None:
            return {"status": "clarify", "goal_ids": [], "rules": set(),
                    "text_out": g.clarification.question if g.clarification else ""}
        r = P.keyword_rules(text, cat)
        return {"status": "spec", "goal_ids": sorted(g.goal.goal_ids), "horizon_terms": g.goal.horizon_terms,
                "preferred_formats": sorted(g.goal.preferred_formats),
                "rules": {tuple(sorted(({"kind": x.kind.value} | x.params()).items())) for x in r.rules}, "text_out": ""}
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="app_harness", choices=["app_harness", "app_seed", "prototype"])
    args = ap.parse_args()
    root = os.environ.get("ENGINE_PATH")
    if not root:
        sys.exit("set ENGINE_PATH to a checkout of wbs/5.1-research")
    run = app_keyword_parser(root, args.target)
    tgt = target(args.target)
    rows = []
    for sid, msg, gold in golds():
        exp = expected_for(gold, tgt)
        s = score(run(msg), exp)
        rows.append({"id": sid, "expect": exp["status"], **s})
    n = len(rows)

    def rate(key, sub=rows):
        v = [r[key] for r in sub if r[key] is not None]
        return f"{sum(v)}/{len(v)}"
    tp, fp, fn = (sum(r[k] for r in rows) for k in ("rules_tp", "rules_fp", "rules_fn"))
    summary = {
        "parser": "app keyword parser", "target": args.target, "messages": n,
        "exact": rate("exact"), "status": rate("status_ok"), "goals": rate("goals_ok"),
        "asks_when_it_should": rate("status_ok", [r for r in rows if r["expect"] == "clarify"]),
        "horizon": rate("horizon_ok"), "formats": rate("formats_ok"),
        "rule_precision": round(tp / (tp + fp), 2) if tp + fp else None,
        "rule_recall": round(tp / (tp + fn), 2) if tp + fn else None,
        "contested_study_hours_as_rule": sum(r["contested_hit"] for r in rows),
        "echoed_unknown_code": sum(r["echoed_unknown"] for r in rows),
    }
    for k, v in summary.items():
        print(f"  {k:32} {v}")
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "parse_eval.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
