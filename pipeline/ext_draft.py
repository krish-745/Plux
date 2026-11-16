"""T019: new skills for external areas (pipeline/EXT_SKILLS.md), for one graph.

Usage (FUNDA_GRAPH=cs|founder|design):
  uv run --project kb python pipeline/ext_draft.py --prep          write draft batches to work/<graph>/ext/draft/in/
  uv run --project kb python pipeline/ext_draft.py --check <out>   check one draft (the graph must still build)
  uv run --project kb python pipeline/ext_draft.py --apply         copy every passing draft to kg/<graph>/ext/courses/
cs drafts from the files no CSE skill fitted (work/cs/ext/missing.jsonl, from ext_apply.py). Founder and design have no
CSE skills, so they draft from every kept file's title, grouped by manifest area.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import build  # noqa: E402
from paths import GRAPH, KG, WORK, kg_glob  # noqa: E402

DIR = WORK / "ext" / "draft"
PREFIX = {"cs": "x_", "founder": "fnd_", "design": "des_"}[GRAPH]
MIN_GROUP, MAX_LINES, MAX_SKILLS = 8, 400, 60


def existing():
    return [json.loads(p.read_text(encoding="utf-8")) for p in kg_glob("*/courses/*.json")]


def prep(goal=None):
    if GRAPH == "cs":
        rows = [json.loads(l) for l in (WORK / "ext" / "missing.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    else:
        rows = [r for r in map(json.loads, (REPO / "work" / "ext" / "ledger.jsonl").read_text(encoding="utf-8").splitlines())
                if r["keep"] and GRAPH in r["graphs"] and r["role"] != "discussion"]
        def snip(r):  # titles like "Lecture 3 notes" say nothing, so add the excerpt's first words
            ex = r.get("excerpt")
            words = (REPO / "work" / "ext" / ex).read_text(encoding="utf-8").split()[:25] if ex else []
            return r["title"] + (": " + " ".join(words) if words else "")
        rows = [{"areas": r["areas"], "course": r["course_name"], "title": snip(r)} for r in rows]
    if goal:  # only the files one goal needs, grouped by their first area in that goal
        keep = set(json.loads((REPO / "pipeline" / "ext_areas.json").read_text(encoding="utf-8"))["_goals"][goal])
        rows = [dict(r, areas=[a for a in r["areas"] if a in keep]) for r in rows if set(r["areas"]) & keep]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["areas"] or ["other"])[0]].append(r)
    small = [a for a, rs in groups.items() if len(rs) < MIN_GROUP]
    if len(small) > 1:
        groups["other"] = [r for a in small for r in groups.pop(a)] + groups.get("other", [])
    areas_map = json.loads((REPO / "pipeline" / "ext_areas.json").read_text(encoding="utf-8")) if GRAPH == "cs" else {}
    courses = existing()
    graph, _, modules, _ = build(courses)
    names = {n["id"]: n["name"] for n in graph["nodes"]}
    by_course = defaultdict(set)
    for m in modules:
        by_course[m["course_id"]] |= set(m["teaches_micro"])
    (DIR / "in").mkdir(parents=True, exist_ok=True)
    (DIR / "out").mkdir(parents=True, exist_ok=True)
    made = []
    for area, rs in sorted(groups.items()):
        if GRAPH == "cs":  # one line per distinct need, not per file
            by_need = defaultdict(list)
            for r in rs:
                by_need[r["missing"].strip().lower()].append(r)
            lines = [f"- needs \"{need}\" ({len(v)} files, e.g. {v[0]['title']} ({v[0]['course']}))"
                     for need, v in sorted(by_need.items(), key=lambda x: -len(x[1]))]
        else:
            lines = list(dict.fromkeys(f"- {r['title']} ({r['course']})" for r in rs))
        served = sorted({a for r in rs for a in r["areas"]}) if area == "other" else [area]
        shown = sorted({s for a in served for c in areas_map.get(a, []) for s in by_course.get(c, ())})
        shown += sorted({s for c in courses if c.get("origin") == "external" for s in by_course.get(c["course_id"], ())})
        for part in range(0, len(lines), MAX_LINES):
            suffix = f"_{part // MAX_LINES + 1}" if len(lines) > MAX_LINES else ""
            name = f"draft_{re.sub(r'[^a-z0-9]+', '_', area)}{suffix}"
            area_id = f"{PREFIX.replace('x_', '')}area_{re.sub(r'[^a-z0-9]+', '_', area)}{suffix}"
            head = [f"# {name} ({GRAPH})", f"area_id: {area_id}", f"prefix: {PREFIX}", f"areas: {json.dumps(served)}", "",
                    "## Existing skills"] + [f"{s} | {names[s]}" for s in shown] + ["", "## Files"]
            (DIR / "in" / f"{name}.md").write_text("\n".join(head + lines[part:part + MAX_LINES]) + "\n", encoding="utf-8")
            made.append((name, len(lines[part:part + MAX_LINES]), len(shown)))
    print(f"{GRAPH}: {len(rows)} files, {len(made)} draft batches")
    for m in made:
        print("  ", *m)


def check_one(path, others=()):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = []
    for k, v in (("course_type", "External"), ("origin", "external"), ("semester", 99)):
        if d.get(k) != v:
            errors.append(f"{k} must be {v!r}")
    if not str(d.get("course_id", "")).startswith(PREFIX.replace("x_", "") + "area_"):
        errors.append("course_id must be the area_id from the batch header")
    ids, n_leaf = [], 0

    def walk(n, depth):
        nonlocal n_leaf
        if "ref" in n:  # reuses a skill another area defines; build() checks it exists
            return
        ids.append(n.get("id", ""))
        if n.get("children"):
            for c in n["children"]:
                walk(c, depth + 1)
        else:
            n_leaf += 1
    for t in d.get("topics", []):
        walk(t, 0)
    errors += [f"{i}: id must start with {PREFIX!r}" for i in ids if not i.startswith(PREFIX)]
    if not 1 <= n_leaf <= MAX_SKILLS:
        errors.append(f"{n_leaf} skills: must be 1 to {MAX_SKILLS}")
    a = d.get("areas")
    if not isinstance(a, list) or not a or not all(isinstance(x, str) and x for x in a):
        errors.append("areas must be the non-empty list from the batch header")
    courses = [c for c in existing() if c["course_id"] != d.get("course_id")] + [d]  # applied drafts are on disk already
    errors += build(courses)[3]
    return d, errors


def main(argv):
    if "--prep" in argv:
        return prep(argv[argv.index("--goal") + 1] if "--goal" in argv else None)
    if "--check" in argv:
        _, errors = check_one(argv[argv.index("--check") + 1])
        print("\n".join(errors) if errors else "ok")
        return 1 if errors else 0
    if "--apply" in argv:
        dest = KG / "ext" / "courses"
        dest.mkdir(parents=True, exist_ok=True)
        good = []
        for p in sorted((DIR / "out").glob("*.json")):
            d, errors = check_one(p)
            if errors:
                print(f"{p.name}: skipped, {len(errors)} problems, e.g. {errors[0]}")
                continue
            good.append(d)
            (dest / f"{d['course_id']}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{GRAPH}: {len(good)} area files in kg/{GRAPH}/ext/courses/")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
