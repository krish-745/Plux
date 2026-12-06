"""seed_data/kg/<graph>/<table>.json: every graph as plain JSON, loaded in SEED_ORDER (kg/load_pg.py export_seed and
load_seed). The common graph holds the first year and the IDE/HSS pool, loaded once; cs and me load on top of it.

- It is anonymous: no private term (.anonymity-local, substring match like scripts/anonymity-check.sh), no real course
  code, no email.
- It is fresh: the cs and common seeds together hold what the current kg/cs JSON loads, so a seed not re-exported after
  a change fails.
- common, cs and me load into one database with no key clash; cs and me refuse to load without common; a cs reset leaves
  common; common refuses a reset under cs; an ME student's courses reach ME and first-year skills (test database
  kb_test, tests/conftest.py; skipped when down).
- The whole seed loads into an empty database in one go and exports back to the same bytes; reloading one graph leaves
  the others' counts alone.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from struct import pack

import pytest

REPO = Path(__file__).resolve().parents[2]
SEED = REPO / "seed_data" / "kg"
sys.path.insert(0, str(REPO / "kg"))

pytestmark = pytest.mark.skipif(not SEED.exists(), reason="no seed exported")


GRAPHS = ("common", "cs", "me", "econ", "founder", "design", "upsc")


def seed_text(graph="cs"):
    """Every file of one graph's seed, as text."""
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted((SEED / graph).glob("*.json")))


def section(graph, table):
    """A seed table's rows, as dicts keyed by column."""
    return json.loads((SEED / graph / f"{table}.json").read_text(encoding="utf-8"))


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
    from build import build, graph_files, load_items, prune_shared
    from ext import load_resources
    from load_pg import rows
    kg = REPO / "kg" / "cs"
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in graph_files("*/courses/*.json", kg).values()]  # with kg/common
    graph, _, _, errors = build(courses)
    assert not errors
    programs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(kg.glob("*/program.json"))]
    sources, qfiles, nfiles = load_items()
    common_intake = {note["id"] for path, notes in nfiles.items()
                     if path.startswith("intake/notes/common_") for note in notes}
    prune_shared(qfiles, nfiles, {n["id"] for n in graph["nodes"] if n["is_leaf"]})
    goals = json.loads((kg / "goals.json").read_text(encoding="utf-8")) if (kg / "goals.json").exists() else []
    d = rows(courses, graph, programs, sources, qfiles, nfiles, goals)
    other_common_notes = common_intake - {row[0] for row in d["notes"]}
    shared_catalogues = load_resources(kg.parent / "common")
    shared_resources = [r for catalogue in shared_catalogues.values() for r in catalogue["resources"]]
    shared_nodes = len(shared_catalogues) + len(shared_resources)
    shared_edges = sum(1 + len(r["covers"]) for r in shared_resources)
    return {"kg_nodes": len(d["nodes"]) + len(other_common_notes) + shared_nodes,
            "kg_edges": len(d["edges"]) + shared_edges, "kg_skills": len(d["skills"]),
            "kg_questions": len(d["questions"]), "kg_notes": len(d["notes"]) + len(other_common_notes), "kg_goals": len(d["goals"]),
            "kg_programme_slots": len(d["slots"])}


def seed_counts(graph="cs"):
    return {p.stem: len(json.loads(p.read_text(encoding="utf-8"))) for p in (SEED / graph).glob("*.json")}


def test_seed_matches_the_json():
    cs, common = seed_counts("cs"), seed_counts("common")  # cs leaves out what common holds, so together they are kg/cs
    for table, n in json_counts().items():
        got = cs[table] + common[table]
        assert got == n, f"{table}: seeds hold {got}, kg/ JSON has {n}: re-export common, then cs (build.py --load --reset --export-seed)"


def test_software_engineer_seed_has_the_course_skill_links():
    goal_id = "goal_software_engineer"
    goals = json.loads((REPO / "kg" / "cs" / "goals.json").read_text(encoding="utf-8"))
    goal = next(row for row in goals if row["id"] == goal_id)
    source = {row["skill"]: row["w"] for row in goal["skills"]}
    edges = [row for row in section("cs", "kg_edges")
             if row["src"] == goal_id and row["type"] == "needs"]
    assert len(goal["skills"]) == len(source) == len(edges) == 307
    assert {row["dst"]: row["w"] for row in edges} == source
    expected = dict.fromkeys((
        "conditional_probability_bayes",
        "confidence_intervals",
        "data_science_process",
        "dav_case_studies",
        "dav_dbscan",
        "dav_decision_trees",
        "dav_hierarchical",
        "dav_kmeans",
        "dav_knn",
        "dav_missing_values",
        "dav_preprocessing_tasks",
        "distributions_outliers",
        "ds_dbscan",
        "ds_decision_trees",
        "ds_kmeans",
        "ds_knn",
        "ds_linear_regression",
        "ds_naive_bayes",
        "ds_pca",
        "expectation_variance",
        "hypotheses_errors",
        "matplotlib_plots",
        "numpy_arrays",
        "probability_axioms",
        "scikit_learn_workflow",
        "simulating_distributions",
    ), 0.2)
    expected.update(python_basics=0.7, data_cleaning_pandas=0.4,
                    ds_model_evaluation=0.4, pandas_dataframes=0.4)
    assert {skill: source[skill] for skill in expected} == expected
    assert goal["review"]["status"] == "proposed"


def test_goals_reach_the_computer_graphics_elective():
    """Stream 4 (wbs/4.1-course-skill-mapping) goal weights on IDE-course skills, restored so IDE picks follow the goal."""
    goals = {row["id"]: {s["skill"]: s["w"] for s in row["skills"]}
             for row in json.loads((REPO / "kg" / "cs" / "goals.json").read_text(encoding="utf-8"))}
    edges = {(r["src"], r["dst"]): r["w"] for r in section("cs", "kg_edges") if r["type"] == "needs"}
    for goal, skills in (
        ("goal_ai_engineer", ("homogeneous_coordinates", "transforms_3d", "quadtree_octree", "dav_svm", "maximum_likelihood")),
        ("goal_software_engineer", ("rendering_pipeline", "bsp_trees", "quadtree_octree", "z_buffer", "bresenham")),
    ):
        for skill in skills:
            assert goals[goal][skill] > 0 and edges[(goal, skill)] == goals[goal][skill], (goal, skill)
    for unrelated in ("display_devices", "fractals", "csg_solids"):
        assert unrelated not in goals["goal_software_engineer"] and unrelated not in goals["goal_ai_engineer"]


def test_seed_has_slots_and_ltpc():
    """The planner reads elective slots and L-T-P-C from Postgres (kb/migrations/009), not program.json."""
    def slot_set(graph):
        return {(r["programme"], r["slot"], r["course_id"]) for r in section(graph, "kg_programme_slots")}
    slots = slot_set("cs")
    assert ("cse", "DE-I", "CSX29") in slots and ("aids", "IDE-I", "PHX03") in slots  # PHX03 lives in kg/common
    every = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(REPO.glob("kg/*/*/program.json"))]
    want = {(p["program_id"], s, c) for p in every for s, cs in p["electives"].items() for c in cs}
    assert slots | slot_set("me") | slot_set("econ") == want
    assert not section("common", "kg_programme_slots")
    ltpc = {r["id"]: r["ltpc"] for g in ("cs", "me", "econ", "common") for r in section(g, "kg_courses")
            if r["course_type"] != "External"}
    assert ltpc["CSX29"] == "3-0-0-3" and all(v is not None for v in ltpc.values())


def test_seed_reset_loads_empty_database(test_dsn, request):
    """A full reset is valid on a fresh database as well as an existing one."""
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    from load_pg import load_seed

    c = psycopg.connect(test_dsn)
    request.addfinalizer(c.close)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    first = load_seed(c, SEED, reset=True)
    second = load_seed(c, SEED, reset=True)
    assert set(first) == {"common", "cs", "me", "econ", "founder", "design"}
    assert first == second


def test_seeds_share_a_database(test_dsn, request):
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    from load_pg import load_seed

    def load(graph, **kw):
        return load_seed(c, SEED, only=[graph], **kw)[graph]

    def count(graph):
        return c.execute("SELECT count(*) FROM kg_nodes WHERE graph = %s", (graph,)).fetchone()[0]

    c = psycopg.connect(test_dsn)
    request.addfinalizer(c.close)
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
    coverage = defaultdict(set)
    for node_id, course_id in c.execute("SELECT node_id, course_id FROM kg_node_courses"):
        coverage[node_id].add(course_id)
    # The exported graph keeps Python floats while PostgreSQL stores a 32-bit real.
    def real_weight(value):
        return None if value is None else pack("!f", value)

    edges = {(s, d, t): real_weight(w) for s, d, t, w in c.execute("SELECT src, dst, type, w FROM kg_edges")}
    qs = {r[0]: r[1:] for r in c.execute("SELECT q.id, q.format, s.marks FROM kg_questions q"
                                         " LEFT JOIN kg_question_sources s ON s.question_id = q.id WHERE q.kind = 'question'")}
    for out in ("cs/cse", "cs/aids", "me/me"):
        g = json.loads((REPO / "kg" / out / "out" / "graph.json").read_text(encoding="utf-8"))
        leaves = {n["id"]: (n["name"], n["course_id"], n["source"]) for n in g["nodes"] if n.get("is_leaf")}
        want = {x["course_id"]: (x["course_name"], x["course_type"], x["semester"], x["ltpc"], x["credits"]) for x in g["courses"]}
        projected = {}
        for i in leaves:
            name, home, source = skills[i]
            if home not in want:
                home = min(coverage[i].intersection(want))
            projected[i] = name, home, source
        assert projected == leaves, out
        assert {i: courses.get(i) and (*courses[i][:4], float(courses[i][4])) for i in want} == want, out
        # every link, with its weight where graph.json has one (requires, covers, tests, needs, derived_from, part_of)
        bad = [(e["from"], e["to"]) for e in g["edges"] if (e["from"], e["to"], e["type"]) not in edges
               or "w" in e and edges[e["from"], e["to"], e["type"]] != real_weight(e["w"])]
        assert not bad, (out, len(bad), bad[:3])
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


@pytest.mark.parametrize("graph", GRAPHS)
def test_seed_holds_only_its_graph(graph):
    """Graphs share one database (kb/migrations/007): every node in a graph's block is tagged with that graph."""
    nodes = section(graph, "kg_nodes")
    assert nodes and {n["graph"] for n in nodes} == {graph}


def test_seed_order():
    from load_pg import SEED_ORDER, read_seed
    assert SEED_ORDER == GRAPHS and list(read_seed(SEED)) == list(GRAPHS)
    assert sorted(p.name for p in SEED.iterdir()) == sorted(GRAPHS)


def test_seed_round_trip(test_dsn, tmp_path, request):
    """The whole seed fills an empty database in one go, every edge lands in its block's graph (kb/migrations/010),
    the database exports the same rows, and reloading founder leaves every other graph alone."""
    psycopg = pytest.importorskip("psycopg")
    from kb.db import migrate
    from load_pg import export_seed, load_seed

    def counts():
        return dict(c.execute("SELECT graph, count(*) FROM kg_nodes GROUP BY 1").fetchall()), \
            dict(c.execute("SELECT graph, count(*) FROM kg_edges GROUP BY 1").fetchall())

    c = psycopg.connect(test_dsn)
    request.addfinalizer(c.close)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    loaded = load_seed(c, SEED)
    assert list(loaded) == list(GRAPHS)
    tagged = {row['question_id']: row['signals'] for row in json.loads(
        (SEED / 'cs' / 'kg_answer_grading.json').read_text(encoding='utf-8')) if row.get('signals') and any(row['signals'])}
    assert sum(sum(signal is not None for signal in signals) for signals in tagged.values()) >= 6
    assert all(any(question.startswith(f'g_{family}_') for question in tagged)
               for family in ('gate_numeric2', 'gate_numeric3', 'gate_numeric4'))
    assert dict(c.execute('SELECT question_id, signals FROM kg_answer_grading WHERE question_id = ANY(%s)',
                          (list(tagged),)).fetchall()) == tagged
    nodes, edges = counts()
    assert nodes == {g: loaded[g]["kg_nodes"] for g in GRAPHS} and edges == {g: loaded[g]["kg_edges"] for g in GRAPHS}
    export_seed(c, tmp_path)
    files = sorted(p.relative_to(SEED) for p in SEED.rglob("*.json"))
    assert files == sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*.json"))

    def rows(path, table):
        def freeze(value, key=None):
            if table == "kg_edges" and key == "w" and value is not None:
                return ("real", pack("!f", value))
            if isinstance(value, dict):
                return tuple((k, freeze(v, k)) for k, v in sorted(value.items()))
            if isinstance(value, list):
                return tuple(freeze(v) for v in value)
            return value

        return Counter(freeze(row) for row in json.loads(path.read_text(encoding="utf-8")))

    for f in files:
        # Row order and JSON number spelling are not data. Edge weights use PostgreSQL `real` precision.
        assert rows(tmp_path / f, f.stem) == rows(SEED / f, f.stem), f
    load_seed(c, SEED, only=["founder"], reset=True)
    assert counts() == (nodes, edges)
