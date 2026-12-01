"""Pull what the cohort needs from other streams, at pinned commits, into the git-ignored catalogue/.

    python evals/cohort/pull.py            # uses PINS below; needs `git fetch` to have the commits
    python evals/cohort/pull.py --check    # exit 1 if catalogue/ is missing or was pulled from other pins

Reads, never copies into tracked files (D007): stream 4's graphs (4.1 CS, 4.2 ME), stream 5's card sample and
ordinance constants, stream 1's onboarding options. The generator reads only catalogue/, so a cohort is fully
determined by PINS plus the generator's own seed. Course codes stay aliases (4.1 kg/SCHEMA.md): this script
fails if a real-shaped code reaches catalogue/.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "catalogue"

PINS = {
    "cs_graph": "1d32a5de1bfd94aab9d77d4f07a981a04a7d3a18",   # origin/wbs/4.1-knowledge-graphs
    "me_graph": "60472606246494c596d408b391b6405f1c86da06",   # origin/wbs/4.2-me-graph
    "engine": "1c37449d675eb1b0647b8c6ae218de1b41628ff2",     # origin/wbs/5.1-research
    "frontend": "fd765507ad0513ac1394ac1c4e496d115768fecd",   # origin/wbs/1.2-plan-you-screens
}
REAL_CODE = re.compile(r"\b[A-Z]{2,4}\d{3,4}\b")  # 4.1 kg/SCHEMA.md: build.py fails on this shape in kg/


def show(ref: str, path: str) -> str:
    r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise SystemExit(f"cannot read {path} at {ref[:8]}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout.decode("utf-8")


def ls(ref: str, path: str) -> list[str]:
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, path], cwd=ROOT, capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x]


def walk_course(course: dict) -> tuple[dict, dict, list]:
    """Leaves and topics from a course file (for ME, which has no built graph). Returns (nodes, parent, requires)."""
    nodes, parent, req = {}, {}, []

    def visit(t, up):
        if "ref" in t:
            parent.setdefault(t["ref"], up)
            return
        leaf = "children" not in t
        nodes[t["id"]] = {"name": t["name"], "course": course["course_id"], "leaf": leaf, "source": t.get("source", "inferred")}
        parent[t["id"]] = up
        for r in t.get("requires", []):
            req.append((t["id"], r))
        for c in t.get("children", []):
            visit(c, t["id"])
    for t in course["topics"]:
        visit(t, course["course_id"])
    return nodes, parent, req


def pull_cs(ref: str) -> dict:
    out = {"programmes": {}, "courses": {}, "nodes": {}, "parents": defaultdict(list), "requires": [],
           "questions": {}, "notes_per_leaf": defaultdict(int), "goals": {}}
    for prog in ("cse", "aids"):
        plan = json.loads(show(ref, f"kg/cs/{prog}/program.json"))
        out["programmes"][prog] = {"name": plan["program_name"], "semesters": plan["semesters"], "electives": plan.get("electives", {})}
        g = json.loads(show(ref, f"kg/cs/{prog}/out/graph.json"))
        for c in g["courses"]:
            out["courses"].setdefault(c["course_id"], {k: c[k] for k in ("course_name", "course_type", "semester", "ltpc", "credits")}
                                      | {"programmes": []})["programmes"].append(prog)
        for n in g["nodes"]:
            if n.get("type") in ("question", "note", "goal"):
                if n.get("type") == "question":
                    out["questions"].setdefault(n["id"], {"course": n["course_id"], "source_kind": n["source_kind"],
                                                          "format": n["format"], "marks": n.get("marks"),
                                                          "status": n.get("status"), "tests": {}})
                continue
            out["nodes"].setdefault(n["id"], {"name": n["name"], "course": n.get("course_id"), "leaf": bool(n.get("is_leaf")),
                                              "source": n.get("source", "inferred")})
        for e in g["edges"]:
            t = e["type"]
            if t == "part_of" and e["from"] in out["nodes"]:
                if e["to"] not in out["parents"][e["from"]]:
                    out["parents"][e["from"]].append(e["to"])
            elif t == "requires":
                out["requires"].append((e["from"], e["to"]))
            elif t == "tests" and e["from"] in out["questions"]:
                out["questions"][e["from"]]["tests"][e["to"]] = e.get("w", 1.0)
            elif t == "covers":
                out["notes_per_leaf"][e["to"]] += 1
            elif t == "needs":
                out["goals"].setdefault(e["from"], {})[e["to"]] = e.get("w", 1.0)
        for q in json.loads(show(ref, f"kg/cs/{prog}/out/questions.json")):
            if q["question_id"] in out["questions"]:
                out["questions"][q["question_id"]]["difficulty"] = q["difficulty_weight"]
                out["questions"][q["question_id"]]["module"] = q["parent_node_id"]
    # exam and year live in the per-course question files
    for path in [p for p in ls(ref, "kg/cs") if "/questions/" in p and p.endswith(".json")]:
        for q in json.loads(show(ref, path)).get("questions", []):
            if q["id"] in out["questions"]:
                out["questions"][q["id"]].update({"exam": q.get("exam"), "year": q.get("year")})
    out["requires"] = sorted(set(out["requires"]))
    return out


def pull_me(ref: str, cs: dict) -> dict:
    plan = json.loads(show(ref, "kg/me/me/program.json"))
    common = {}
    for path in ls(ref, "kg/me/common/courses"):
        c = json.loads(show(ref, path))
        common[c["course_id"]] = {k: c[k] for k in ("course_name", "course_type", "semester", "ltpc", "credits")}
    known = set(common) | {c for c in cs["courses"]}
    plan_codes = sorted({x for s in plan["semesters"].values() for x in s} | {x for g in plan["electives"].values() for x in g})
    return {"name": plan["program_name"], "semesters": plan["semesters"], "electives": plan["electives"],
            "common_courses": common, "outside_kb": [c for c in plan_codes if c not in known],
            "goals": json.loads(show(ref, "kg/me/goals.json"))}


def pull_engine(ref: str) -> dict:
    cards = json.loads(show(ref, "engine/data/cards.sample.json"))["cards"]
    ordn = show(ref, "experiments/prototype_1/ordinance.py")
    consts = {m.group(1): float(m.group(2)) for m in re.finditer(r"^([A-Z_]+)\s*=\s*([\d.]+)", ordn, re.M)}
    return {"cards": cards, "ordinance": consts}


def pull_frontend(ref: str) -> dict:
    """The onboarding options, read from the screen's source so the cohort uses the UI's own words."""
    src = show(ref, "frontend/src/base/OnboardingScreen.tsx")
    lists = {}
    for name in ("YEARS", "ELECTIVES", "BRANCHES"):
        m = re.search(rf"const {name}\s*=\s*\[([^\]]*)\]", src)
        if m:
            lists[name.lower()] = re.findall(r"'([^']*)'", m.group(1))
    for name in ("TIMES", "VOICES"):
        m = re.search(rf"const {name}\s*=\s*\[(.*?)\n\]", src, re.S)
        lists[name.lower()] = [list(x) for x in re.findall(r"\{ id: '([^']+)', line: '([^']+)'", m.group(1))] if m else []
    m = re.search(r"\[('Sure'[^\]]*)\]\.map", src)
    lists["confidence"] = re.findall(r"'([^']*)'", m.group(1)) if m else []
    lists["dont_know"] = "Don’t know" if "Don’t know" in src else None
    log = show(ref, "frontend/src/mvp/log.ts")
    m = re.search(r"NOT_THIS\s*=\s*\[([^\]]*)\]", log)
    lists["not_this"] = re.findall(r"'([^']*)'", m.group(1)) if m else []
    cal = show(ref, "frontend/src/mvp/CalendarStep.tsx")
    m = re.search(r"GRADES\s*=\s*\[([^\]]*)\]", cal)
    lists["grades"] = re.findall(r"'([^']*)'", m.group(1)) if m else []
    return lists


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        meta = OUT / "pins.json"
        ok = meta.exists() and json.loads(meta.read_text(encoding="utf-8")) == PINS
        print("catalogue matches PINS" if ok else "catalogue missing or stale: run python evals/cohort/pull.py")
        sys.exit(0 if ok else 1)
    cs = pull_cs(PINS["cs_graph"])
    files = {
        "cs.json": cs,
        "me.json": pull_me(PINS["me_graph"], cs),
        "engine.json": pull_engine(PINS["engine"]),
        "frontend.json": pull_frontend(PINS["frontend"]),
    }
    OUT.mkdir(exist_ok=True)
    for name, obj in files.items():
        text = json.dumps(obj, sort_keys=True, ensure_ascii=False, default=list)
        if name != "frontend.json" and (bad := sorted(set(REAL_CODE.findall(text)))):
            raise SystemExit(f"{name}: real-shaped course codes reached the catalogue: {bad[:5]}")
        (OUT / name).write_text(text, encoding="utf-8")
    (OUT / "pins.json").write_text(json.dumps(PINS), encoding="utf-8")
    q = cs["questions"]
    print(f"cs: {len(cs['courses'])} courses, {sum(n['leaf'] for n in cs['nodes'].values())} leaves, {len(cs['requires'])} requires, "
          f"{len(q)} questions ({sum('difficulty' in x for x in q.values())} with difficulty), goals {list(cs['goals'])}")
    me = files["me.json"]
    print(f"me: {len(me['common_courses'])} common courses, {len(me['outside_kb'])} plan codes outside the graph")
    print(f"engine: {len(files['engine.json']['cards'])} cards; ordinance {files['engine.json']['ordinance']}")
    print(f"frontend: {files['frontend.json']}")


if __name__ == "__main__":
    main()
