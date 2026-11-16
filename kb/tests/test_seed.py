"""kg/<graph>/seed/kg.seed.gz: one whole graph in one file (kg/load_pg.py export_seed and load_seed).
kg/common/seed holds the first year and the IDE/HSS pool, loaded once; the cs and me seeds load on top of it.

- It is anonymous: no private term (.anonymity-local, substring match like scripts/anonymity-check.sh, which skips this
  binary file), no real course code, no email.
- It is fresh: the cs and common seeds together hold what the current kg/cs JSON loads, so a seed not re-exported after
  a change fails.
- common, cs and me load into one database with no key clash; cs and me refuse to load without common; a cs reset leaves
  common; common refuses a reset under cs; an ME student's courses reach ME and first-year skills (test database
  kb_test, tests/conftest.py; skipped when down).
"""
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SEED = REPO / "kg" / "cs" / "seed" / "kg.seed.gz"  # the CSE graph (D014)
sys.path.insert(0, str(REPO / "kg"))

pytestmark = pytest.mark.skipif(not SEED.exists(), reason="no seed exported")


def seed_path(graph):
    return REPO / "kg" / graph / "seed" / "kg.seed.gz"


def seed_text(graph="cs"):
    return gzip.decompress(seed_path(graph).read_bytes()).decode("utf-8")


@pytest.mark.parametrize("graph", ["cs", "me", "common"])
def test_seed_is_anonymous(graph):
    text = seed_text(graph)
    local = REPO / ".anonymity-local"
    if local.exists():
        terms = [t.strip() for t in local.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")]
        hits = [i for i, t in enumerate(terms) if t.lower() in text.lower()]
        assert not hits, f"private terms (by line number in .anonymity-local) found in the seed: {hits}"
    from build import REAL_CODE
    assert not REAL_CODE.search(text), "a real course code is in the seed"
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), "an email address is in the seed"


def json_counts():
    from build import build, graph_files, load_items
    from load_pg import rows
    kg = REPO / "kg" / "cs"
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in graph_files("*/courses/*.json", kg).values()]  # with kg/common
    graph, _, _, errors = build(courses)
    assert not errors
    programs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(kg.glob("*/program.json"))]
    sources, qfiles, nfiles = load_items()
    goals = json.loads((kg / "goals.json").read_text(encoding="utf-8")) if (kg / "goals.json").exists() else []
    d = rows(courses, graph, programs, sources, qfiles, nfiles, goals)
    return {"kg_nodes": len(d["nodes"]), "kg_edges": len(d["edges"]), "kg_skills": len(d["skills"]),
            "kg_questions": len(d["questions"]), "kg_notes": len(d["notes"]), "kg_goals": len(d["goals"]),
            "kg_programme_slots": len(d["slots"])}


def seed_counts(graph="cs"):
    counts, table = {}, None
    for line in seed_text(graph).splitlines():
        if line.startswith("\\. "):
            table = line.split()[1]
            counts[table] = 0
        else:
            counts[table] += 1
    return counts


def test_seed_matches_the_json():
    cs, common = seed_counts("cs"), seed_counts("common")  # cs leaves out what common holds, so together they are kg/cs
    for table, n in json_counts().items():
        got = cs[table] + common[table]
        assert got == n, f"{table}: seeds hold {got}, kg/ JSON has {n}: re-export common, then cs (build.py --load --reset --export-seed)"


def section(graph, table):
    """A seed table's rows, as lists of column values."""
    out, cur = [], None
    for line in seed_text(graph).splitlines():
        if line.startswith(r"\. "):
            cur = line.split()[1]
        elif cur == table:
            out.append(line.split("\t"))
    return out


def test_seed_has_slots_and_ltpc():
    """The planner reads elective slots and L-T-P-C from Postgres (kb/migrations/009), not program.json."""
    slots = {(p, s, c) for p, s, c, _ in section("cs", "kg_programme_slots")}
    assert ("cse", "DE-I", "CSX29") in slots and ("aids", "IDE-I", "PHX03") in slots  # PHX03 lives in kg/common
    every = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(REPO.glob("kg/*/*/program.json"))]
    want = {(p["program_id"], s, c) for p in every for s, cs in p["electives"].items() for c in cs}
    assert slots | {(p, s, c) for p, s, c, _ in section("me", "kg_programme_slots")} == want
    assert not section("common", "kg_programme_slots")
    ltpc = {r[0]: r[10] for g in ("cs", "me", "common") for r in section(g, "kg_courses")}
    assert ltpc["CSX29"] == "3-0-0-3" and all(v != r"\N" for k, v in ltpc.items() if not k.startswith(("x_", "des_", "fnd_")))


def test_seeds_share_a_database(test_dsn, monkeypatch):
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    import load_pg
    from load_pg import load_seed

    def load(graph, **kw):
        monkeypatch.setattr(load_pg, "GRAPH", graph)
        return load_seed(c, seed_path(graph), **kw)

    def count(graph):
        return c.execute("SELECT count(*) FROM kg_nodes WHERE graph = %s", (graph,)).fetchone()[0]

    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    with pytest.raises(SystemExit):  # cs sits on common
        load("cs")
    c.rollback()
    counts = {g: load(g) for g in ("common", "cs", "me")}  # no key clash
    for g, n in counts.items():
        assert count(g) == n["kg_nodes"], g
    assert c.execute("SELECT count(*) FROM kg_notes WHERE document_id IS NULL").fetchone()[0] == 0
    assert c.execute("SELECT count(*) FROM kg_question_sources WHERE document_id IS NULL").fetchone()[0] == 0
    texts = "SELECT count(*) FROM kg_questions q JOIN kg_nodes n USING (id) WHERE n.graph = %s AND q.question_text IS NOT NULL"
    assert c.execute(texts, ("cs",)).fetchone()[0] > 1000 and c.execute(texts, ("common",)).fetchone()[0] > 1000
    with pytest.raises(SystemExit):  # a second load would overwrite admin edits
        load("cs")
    c.rollback()
    assert load("cs", reset=True)["kg_nodes"] == count("cs") and count("common") == counts["common"]["kg_nodes"]
    with pytest.raises(SystemExit):  # emptying common would cascade away cs and me edges into it
        load("common", reset=True)
    c.rollback()
    # an ME student: skills under the courses of the me programme, up the part_of edges
    reach = c.execute("""WITH RECURSIVE up(skill, node) AS (
                             SELECT n.id, n.id FROM kg_nodes n WHERE n.kind = 'skill'
                             UNION SELECT up.skill, e.dst FROM up JOIN kg_edges e ON e.src = up.node AND e.type = 'part_of')
                         SELECT n.graph, count(DISTINCT up.skill) FROM up JOIN kg_courses k ON k.id = up.node
                         JOIN kg_nodes n ON n.id = up.skill WHERE 'me' = ANY(k.programmes) GROUP BY 1""").fetchall()
    assert {g for g, n in reach if n} == {"me", "common"}, reach
    # the planner can read from Postgres what it reads from each programme's out/graph.json (realdata.build_seed)
    skills = {r[0]: r[1:] for r in c.execute("SELECT id, name, course_id, source FROM kg_skills")}
    courses = {r[0]: r[1:] for r in c.execute("SELECT id, name, course_type, semester, ltpc, credits FROM kg_courses")}
    edges = {(s, d, t): w for s, d, t, w in c.execute("SELECT src, dst, type, w FROM kg_edges")}
    qs = {r[0]: r[1:] for r in c.execute("SELECT q.id, q.format, s.marks FROM kg_questions q"
                                         " LEFT JOIN kg_question_sources s ON s.question_id = q.id WHERE q.kind = 'question'")}
    for out in ("cs/cse", "cs/aids", "me/me"):
        g = json.loads((REPO / "kg" / out / "out" / "graph.json").read_text(encoding="utf-8"))
        leaves = {n["id"]: (n["name"], n["course_id"], n["source"]) for n in g["nodes"] if n.get("is_leaf")}
        assert {i: skills.get(i) for i in leaves} == leaves, out
        want = {x["course_id"]: (x["course_name"], x["course_type"], x["semester"], x["ltpc"], x["credits"]) for x in g["courses"]}
        assert {i: courses.get(i) and (*courses[i][:4], float(courses[i][4])) for i in want} == want, out
        # every link, with its weight where graph.json has one (requires, covers, tests, needs, derived_from, part_of)
        bad = [(e["from"], e["to"]) for e in g["edges"] if (e["from"], e["to"], e["type"]) not in edges
               or "w" in e and float(edges[e["from"], e["to"], e["type"]]) != e["w"]]
        # shortcut: one row can't hold two weights. These kg/common questions also test a cs-only skill, so the common
        # load scales their common link to 1.0 (build.py prune_shared) while cs reads 0.5 and 0.3. Upgrade to a
        # per-graph weight if more appear.
        assert set(bad) <= {("q_csx03_quiz2011_434010_a40_e", "splay_trees"),
                            ("q_csx03_ese2014_024187_1h", "step_counting")}, (out, len(bad), bad[:3])
        want = {n["id"]: (n["format"], n.get("marks")) for n in g["nodes"] if n.get("type") == "question"}
        got = {i: qs.get(i) and (qs[i][0], None if qs[i][1] is None else float(qs[i][1])) for i in want}
        assert got == want, (out, [i for i in want if got[i] != want[i]][:3])
    # external resources (kg/cs/ext): name, role, url, licence, and the course each belongs to
    res = {r[0]: r[1:] for r in c.execute("SELECT id, name, role, url, licence FROM kg_resources")}
    for f in sorted((REPO / "kg" / "cs" / "ext" / "resources").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for r in d["resources"]:
            assert res.get(r["id"]) == (r["title"], r["role"], r.get("url"), r.get("licence")), r["id"]
            assert (r["id"], d["course"]["id"], "part_of") in edges, r["id"]
    assert {r[0] for r in c.execute("SELECT id FROM kg_courses WHERE summer")} == {"CSX65", "MEX59"}
    c.close()


@pytest.mark.parametrize("graph", ["cs", "me", "common", "founder", "design"])
def test_seed_holds_only_its_graph(graph):
    """Graphs share one database (kb/migrations/007): every node in a graph's seed is tagged with that graph."""
    path = seed_path(graph)
    lines, table = [], None
    for line in gzip.decompress(path.read_bytes()).decode("utf-8").splitlines():
        if line.startswith(r"\. "):
            table = line.split()[1]
        elif table == "kg_nodes":
            lines.append(line)
    assert lines and {l.split("\t")[-1] for l in lines} == {graph}
