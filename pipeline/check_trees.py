"""Check course trees written per pipeline/TREES.md; with --apply, copy the passing ones into kg/<graph>/<programme>/courses/.

Usage: FUNDA_GRAPH=me uv run pipeline/check_trees.py [ID ...] [--apply]     (no ids: every file in work/<graph>/trees/out/)
A tree fails on: build.py errors with it added to the graph, an id another graph already uses, a real course code,
details that differ from the prep input, an L2 with 1 or more than 8 micro-topics, an L2 cycle, or a micro-topic count
outside the TREES.md band. It warns on leaf names that repeat a known skill's name (often a missed `ref`).
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from paths import GRAPH, KG, WORK, kg_glob  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import REAL_CODE, build, level_cycles, level_sizes, program_view  # noqa: E402

TREES = WORK / "trees"


def band(c):
    """TREES.md micro-topic band for a course."""
    l, _, p, cr = (float(x) for x in c["ltpc"].split("-"))
    if p >= 3 and l <= 1:
        return 12, 20
    return (20, 30) if cr <= 3.5 else (28, 42)


def leaf_names(node):
    if "ref" in node:
        return []
    if "children" not in node:
        return [(node["id"], node["name"])]
    return [x for c in node["children"] for x in leaf_names(c)]


def all_ids(course):
    """Every id a course file defines: topics, middle groups and leaves (refs define none)."""
    out, stack = set(), list(course.get("topics", []))
    while stack:
        n = stack.pop()
        if "id" in n:
            out.add(n["id"])
        stack += n.get("children", [])
    return out


def mentions(err, cid, mine):
    return cid in err or any(re.search(rf"\b{re.escape(i)}\b", err) for i, _ in mine)


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def other_graph_ids():
    """Every id defined in another graph's course files: ids are one primary key across the database."""
    ids = set()
    for p in REPO.glob("kg/*/*/courses/*.json"):
        if p.parents[2].name == GRAPH:
            continue
        for t in json.loads(p.read_text(encoding="utf-8")).get("topics", []):
            stack = [t]
            while stack:
                n = stack.pop()
                if "id" in n:
                    ids.add(n["id"])
                stack += n.get("children", [])
    return ids


def main(argv):
    apply = "--apply" in argv
    ids = [a for a in argv if not a.startswith("--")]
    files = [TREES / "out" / f"{i}.json" for i in ids] if ids else sorted((TREES / "out").glob("*.json"))
    cands = {}
    for f in files:
        try:
            cands[f.stem] = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"{f.stem}: FAIL cannot read: {e}")
    prog_path = next(KG.glob("*/program.json"))
    program = json.loads(prog_path.read_text(encoding="utf-8"))
    kg_files = {json.loads(p.read_text(encoding="utf-8"))["course_id"]: p for p in kg_glob("*/courses/*.json")}
    base = [json.loads(p.read_text(encoding="utf-8")) for cid, p in kg_files.items() if cid not in cands]
    try:  # a bad tree (a duplicate id, a part_of cycle) can make build() raise instead of listing an error
        graph, ontology, modules, errors = build(base + list(cands.values()))
        view, verrs = program_view(program, graph, ontology, modules) if not errors else ({"levels": []}, [])
    except Exception as e:
        print(f"FAIL build crashed with these trees ({', '.join(cands)}): {type(e).__name__}: {e}")
        return 1
    known = {norm(n["name"]): n["id"] for n in graph["nodes"] if n["is_leaf"]} if graph else {}  # build errors: no graph
    others = other_graph_ids()
    ok = []
    for cid, c in cands.items():
        fails, warns = [], []
        meta = json.loads((TREES / "in" / f"{cid}.json").read_text(encoding="utf-8"))["course"]
        fails += [f"{k} is {c.get(k)!r}, prep says {v!r}" for k, v in meta.items() if c.get(k) != v]
        text = json.dumps(c, ensure_ascii=False)
        fails += [f"real course code {m}" for m in sorted(set(REAL_CODE.findall(text)))]
        mine = [x for t in c.get("topics", []) for x in leaf_names(t)]
        fails += [f"id {i} is already used by another graph" for i in sorted(all_ids(c) & others)]
        fails += [f"build: {e}" for e in errors + verrs if mentions(e, cid, mine)]
        lv = [x for x in view["levels"] if x["course_id"] == cid]
        if lv:
            z = level_sizes(lv)
            fails += [f"L2 {t} holds 1 micro-topic" for _, t in z["one_item"]]
            fails += [f"L2 {t} holds {n} micro-topics (max 8)" for _, t, n in z["over"]]
            fails += [f"L2 cycle {' > '.join(cyc[1:])}" for cyc in level_cycles(lv, graph)]
            n = sum(len(t["micro"]) for t in lv[0]["topics"])
            lo, hi = band(c)
            if not lo <= n <= hi:
                fails.append(f"{n} micro-topics, band {lo} to {hi}")
            if z["share_inside"] < 0.9:
                warns.append(f"only {z['share_inside']:.0%} of L2s hold 3 to 8")
            summary = f"{z['topics']} L2, {n} L3"
        else:
            summary = "not in the programme view" if not errors else "not built"
            if not errors:
                fails.append("course is not in program.json")
        for i, name in mine:
            if known.get(norm(name), i) != i:
                warns.append(f"leaf {i} has the same name as {known[norm(name)]}: ref it?")
        print(f"{cid}: {'FAIL' if fails else 'ok'}  {summary}")
        for m in fails:
            print(f"   FAIL {m}")
        for m in warns:
            print(f"   warn {m}")
        if not fails:
            ok.append(cid)
    every = [(cid, [x for t in c.get("topics", []) for x in leaf_names(t)]) for cid, c in cands.items()]
    other_errs = [e for e in errors + verrs if not any(mentions(e, cid, mine) for cid, mine in every)]
    for e in other_errs[:20]:
        print(f"build: {e}")
    if apply and ok and not other_errs:
        dest = prog_path.parent / "courses"
        for cid in ok:
            (dest / f"{cid}.json").write_text(json.dumps(cands[cid], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"applied {len(ok)} to {dest.relative_to(REPO)}")
    return 1 if len(ok) < len(cands) or other_errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
