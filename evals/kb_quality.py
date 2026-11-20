"""CSE knowledge-base quality numbers (T005, I-404): coverage, sources, dates.

Reads an extracted kg/ folder from wbs/4.1-skill-graph:
    mkdir -p /tmp/kg && git archive origin/wbs/4.1-skill-graph kg | tar -x -C /tmp/kg
    python evals/kb_quality.py /tmp/kg/kg
Prints per-course leaves, notes, questions by kind, leaves tested and noted, sources; then core vs elective
totals, review status, past-paper years and goal coverage. Report only: no pass bar yet."""
import json, sys, collections, pathlib

K = pathlib.Path(sys.argv[1])
L = lambda p: json.loads(p.read_text(encoding="utf-8"))
prog = L(K / "cse/program.json")
core = {c: int(s) for s, cs in prog["semesters"].items() for c in cs}
elec = {c: g for g, cs in prog["electives"].items() for c in cs}
listed = list(core) + list(elec)

def course_file(c):
    for f in ("common", "cse"):
        p = K / f / "courses" / f"{c}.json"
        if p.exists():
            return f, L(p)
    return None, None

def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get("children", []))

def load_many(sub):
    out = {}
    for f in ("common", "cse"):
        for p in (K / f / sub).glob("*.json"):
            out[p.stem] = L(p)
    return out

notes = load_many("notes")
qs = load_many("questions")
sources = L(K / "sources.json")
src_by = collections.defaultdict(collections.Counter)
pages_by = collections.Counter()
for s in sources:
    src_by[s["course_id"]][s["kind"]] += 1
    pages_by[s["course_id"]] += s.get("pages") or 0

rows, leaves_all, prov = [], set(), collections.Counter()
years = collections.Counter()
review = collections.Counter()
for c in listed:
    folder, cf = course_file(c)
    if not cf:
        rows.append((c, core.get(c) or elec[c], "MISSING", 0, 0, 0, {}, {}))
        continue
    nodes = list(walk(cf["topics"]))
    leaves = {n.get("id") or n["ref"] for n in nodes if not n.get("children")}
    leaves_all |= leaves
    for n in nodes:
        prov["ref" if "ref" in n else n.get("source", "inferred")] += 1
    nl = notes.get(c, [])
    for n in nl:
        review["note:" + n.get("review", {}).get("status", "?")] += 1
    ql = qs.get(c, {}).get("questions", [])
    kinds = collections.Counter(q.get("source_kind") for q in ql)
    for q in ql:
        review["q:" + q.get("source_kind", "?") + ":" + q.get("review", {}).get("status", "?")] += 1
        if q.get("source_kind") == "pyq" and q.get("year"):
            years[int(q["year"])] += 1
    tested = {t["skill"] for q in ql for t in q.get("tests", [])}
    covered = {t["skill"] for n in nl for t in n.get("covers", [])}
    rows.append((c, core.get(c) or elec[c], folder, len(leaves), len(nl), len(ql), dict(kinds),
                 {"leaf_tested": len(leaves & tested), "leaf_noted": len(leaves & covered), **dict(src_by[c])}))

print("courses listed", len(listed), "core", len(core), "electives", len(elec))
print("semesters with no courses:", [s for s, cs in prog["semesters"].items() if not cs])
print("missing course files:", [r[0] for r in rows if r[2] == "MISSING"])
print("node provenance:", dict(prov))
print()
print("course | sem/group | leaves | notes | questions | q kinds | leaf tested | leaf noted | sources")
for r in rows:
    if r[2] == "MISSING":
        continue
    x = r[7]
    srcs = {k: v for k, v in x.items() if not k.startswith("leaf")}
    print(f"{r[0]} | {r[1]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {x['leaf_tested']} | {x['leaf_noted']} | {srcs}")

def agg(sel):
    rs = [r for r in rows if r[2] != "MISSING" and sel(r)]
    lv = sum(r[3] for r in rs)
    return dict(courses=len(rs), leaves=lv,
                no_notes=[r[0] for r in rs if r[4] == 0], no_questions=[r[0] for r in rs if r[5] == 0],
                no_pyq=[r[0] for r in rs if not r[6].get("pyq")],
                leaf_tested_pct=round(100 * sum(r[7]["leaf_tested"] for r in rs) / max(lv, 1)),
                leaf_noted_pct=round(100 * sum(r[7]["leaf_noted"] for r in rs) / max(lv, 1)))
print()
print("CORE", agg(lambda r: r[0] in core))
print("ELECTIVE", agg(lambda r: r[0] in elec))
print()
print("review status:", dict(review))
print("pyq years:", dict(sorted(years.items())))
tot = sum(years.values())
print("pyq total", tot, "since 2021:", sum(v for y, v in years.items() if y >= 2021), "before 2018:", sum(v for y, v in years.items() if y < 2018))
print("sources by kind (all programmes):", dict(collections.Counter(s["kind"] for s in sources)))

goals = L(K / "goals.json")
graph = L(K / "cse/out/graph.json")
node_ids = {n["id"] for n in graph["nodes"]}
all_tested = {t["skill"] for v in qs.values() for q in v.get("questions", []) for t in q.get("tests", [])}
all_noted = {t["skill"] for v in notes.values() for n in v for t in n.get("covers", [])}
print()
for g in goals:
    sk = {s["skill"] for s in g["skills"]}
    print(f"goal {g['id']}: skills {len(sk)}, not in cse graph {len(sk - node_ids)}, tested {len(sk & all_tested)}, noted {len(sk & all_noted)}")
cov = L(K / "cse/out/coverage.json")
print()
print("coverage.json keys:", {k: (len(v) if isinstance(v, list) else v) for k, v in cov.items()})
print("gaps.json:", L(K / "cse/out/gaps.json"))
