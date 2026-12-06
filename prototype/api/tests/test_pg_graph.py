"""R8: the planner reads the graph from Postgres. The edit test uses a transaction that is rolled back, so the shared
database is never left changed. Needs the shared Postgres (read only otherwise); skips without it."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import psycopg
import pytest
from psycopg.rows import dict_row

from prototype.api import pg_graph
from prototype.api.config import ROOT, get_p1_settings

STUDENT, COURSE, NEW_CREDITS = "S010", "CSX17", 9  # an elective in a Mechanical student's plan; a bigger one moves it


@pytest.fixture()
def conn():
    try:
        c = psycopg.connect(get_p1_settings().database_url, connect_timeout=3, row_factory=dict_row)
    except Exception:
        pytest.skip("Postgres not running (prototype/up.sh)")
    if not c.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes) AS x").fetchone()["x"]:
        pytest.skip("kg_* tables are empty")
    yield c
    c.rollback()
    c.close()


def _plan(conn, *, placement_requests=None, rules=None) -> dict:
    from experiments.prototype_1_3 import kt_variants as V
    from experiments.prototype_1_3 import realdata as R
    from experiments.prototype_1_3 import settings as engine_settings
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.orchestrator import Buddy
    from experiments.prototype_1_3.rules import REAL_RULES
    from experiments.prototype_1_3.schemas import Calibration
    from prototype.api import engine

    s = get_p1_settings()
    root = s.students_dir
    engine_settings.use(s.preset)
    from experiments.prototype_1_3 import kt_engine as kt

    # V.installed() restores the *baseline* on exit, which would switch off the app world's own variant (and its
    # forgetting) for every later test in this process. Put back whatever was installed before.
    saved = {name: getattr(kt, name) for name in V._ORIG}
    try:
        return _plan_in(conn, V, R, Store, Buddy, REAL_RULES, Calibration, engine, root,
                        placement_requests=placement_requests, rules=rules)
    finally:
        for name, fn in saved.items():
            setattr(kt, name, fn)


def _plan_in(conn, V, R, Store, Buddy, REAL_RULES, Calibration, engine, root, *, placement_requests=None, rules=None) -> dict:
    with V.installed(V.VARIANTS[engine.BELIEF_VARIANT]), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        from prototype.api import programmes

        programmes.install()  # as the app does: each student planned against their own programme
        kg, c2l = pg_graph.make_world(conn=conn)
        profile = R.profile_dict(engine._read_profile(root, STUDENT), kg, c2l)
        if placement_requests:
            profile["placement_requests"] = placement_requests
        store = Store(kg, Calibration(), path=Path(tmp) / "e.sqlite")
        buddy = Buddy(store, rules=dict(REAL_RULES) if rules is None else rules, llm=None)
        buddy.reset_all([profile])
        buddy.initial_plan(STUDENT)
        plan = store.latest_plan(STUDENT)[1]
        return {"credits": kg.courses[COURSE].credits, "semesters": plan["semesters"]}


def test_an_admin_edit_to_credits_changes_the_next_plan(conn):
    # The seeded profile does not place CSX17 by default, and REAL_RULES currently has no
    # total-credit cap. Bind semester 4 so the credit edit must change a feasible plan.
    from experiments.prototype_1_3.rules import REAL_RULES

    rules = {**REAL_RULES, "max_total_credits_per_sem": 25}
    placement_requests = {COURSE: 4}
    before = _plan(conn, placement_requests=placement_requests, rules=rules)
    conn.execute("UPDATE kg_courses SET credits = %s WHERE id = %s", (NEW_CREDITS, COURSE))
    try:
        after = _plan(conn, placement_requests=placement_requests, rules=rules)
    finally:
        conn.rollback()  # the shared database is left as it was
    assert before["credits"] != NEW_CREDITS and after["credits"] == NEW_CREDITS
    assert after["semesters"] != before["semesters"]
    assert _plan(conn, placement_requests=placement_requests, rules=rules)["semesters"] == before["semesters"], \
        "the edit was not rolled back"


def test_the_switch_is_on_by_default(monkeypatch):
    monkeypatch.delenv("P1_KG_FROM_PG", raising=False)
    assert get_p1_settings().kg_from_pg is True
    monkeypatch.setenv("P1_KG_FROM_PG", "0")
    assert get_p1_settings().kg_from_pg is False


def test_the_adapter_has_the_kglib_shape(conn):
    g = pg_graph.load("cse", conn)
    assert set(g) == {"program", "courses", "nodes", "edges"}
    assert all("from" in e and "to" in e and "src" not in e for e in g["edges"])
    assert any(c["course_id"].startswith("CEX") for c in g["courses"]), "a cs load includes the common part"


def test_the_merged_planner_keeps_goal_weights_for_other_programmes_electives(conn):
    rows = conn.execute(
        "SELECT dst, w FROM kg_edges WHERE src = 'goal_software_engineer' AND type = 'needs'"
    )
    published = {row["dst"]: round(float(row["w"]), 4) for row in rows}
    kg, _ = pg_graph.make_world(conn=conn)
    weights = kg.goals["GOAL_SDE"].weights
    expected, actual = {}, {}
    for code, minimum in (("CSX17", 21), ("CSX47", 9)):
        taught = kg.courses[code].teaches.keys()
        expected[code] = {skill: published[skill] for skill in taught & published.keys()}
        assert len(expected[code]) >= minimum, f"{code} is missing published Software Engineer links"
        actual[code] = {skill: weights[skill] for skill in taught & weights.keys()}

    cse_nodes = {n["id"] for n in pg_graph.load("cse", conn)["nodes"]}
    me_nodes = {n["id"] for n in pg_graph.load("me", conn)["nodes"]}
    assert "goal_software_engineer" in cse_nodes - me_nodes
    assert expected["CSX47"].keys() & (me_nodes - cse_nodes)
    assert actual == expected


@pytest.mark.parametrize(("programme", "genetic_algorithm_course"), [("cse", "CSX35"), ("aids", "CSX39_AIDS")])
def test_the_adapter_resolves_course_references_within_each_programme(conn, programme, genetic_algorithm_course):
    graph = pg_graph.load(programme, conn)
    courses = {c["course_id"] for c in graph["courses"]}
    homes = {n["id"]: n["course_id"] for n in graph["nodes"] if "course_id" in n}
    assert set(homes.values()) <= courses
    assert homes["genetic_algorithm_basics"] == genetic_algorithm_course


def test_no_runtime_code_in_the_api_reads_a_graph_file():
    hits = []
    for f in (ROOT / "prototype" / "api").rglob("*.py"):
        if "tests" in f.parts or f.name == "pg_graph.py":
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"graph\.json|SOURCE\.json|program\.json|kglib", line):
                hits.append(f"{f.name}:{n}: {line.strip()}")
    assert not hits, hits
