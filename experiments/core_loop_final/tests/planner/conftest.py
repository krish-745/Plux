"""Every prototype 2 test runs on Postgres with stream 4's graph loaded (experiments/prototype_2/pg_setup.sh).

No database is a failure, never a skip: the core loop is only checked against Postgres. Each test gets its own schema
for the p2_* tables, so tests never see each other's students; the kg_* tables are read from `public`.
"""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import psycopg
import pytest

from experiments.core_loop_final.planner import store
from experiments.core_loop_final.planner.prior import CourseGrade

T0 = datetime(2026, 7, 1, 9, 0, tzinfo=UTC)


def save_facts_with_first_year_passes(onboarding, conn, student, at, *, programme, semester, **facts):
    """Supply first-year results for scenarios testing other parts of the planner."""
    options = (facts.get("constraints") or {}).get("semester_plan", {})
    records = list(facts.pop("grades", None) or ())
    known = (set(facts.get("not_passed") or ()) | options.get("failed_courses", {}).keys()
             | set(options.get("academic_records", {}).get("attendance_debarred_courses", ()))
             | {grade.course_id for grade in records})
    for (code,) in conn.execute(
        """SELECT id FROM kg_courses WHERE %s = ANY(programmes) AND course_type = 'Core'
           AND semester <= 2 AND semester < %s ORDER BY id""", (programme, semester),
    ):
        if code not in known:
            records.append(CourseGrade(code, 0.8, at))
    onboarding.save_facts(student, at, programme=programme, semester=semester, grades=records, **facts)


def _url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        pytest.fail("prototype 2 tests need Postgres: run experiments/prototype_2/pg_setup.sh and export DATABASE_URL",
                    pytrace=False)
    return url


@pytest.fixture(scope="session")
def pg_url() -> str:
    url = _url()
    try:
        with psycopg.connect(url) as c:
            if not c.execute("SELECT to_regclass('kg_nodes') IS NOT NULL").fetchone()[0]:
                pytest.fail("the knowledge graph is not loaded: run experiments/prototype_2/pg_setup.sh", pytrace=False)
    except psycopg.OperationalError as e:
        pytest.fail(f"cannot reach Postgres at DATABASE_URL: {e}", pytrace=False)
    return url


@pytest.fixture(autouse=True, scope="session")
def _postgres_required(pg_url):
    """Every test, even a pure one, fails when Postgres with the graph is not there."""


@pytest.fixture
def pg(pg_url):
    schema = f"p2t_{uuid.uuid4().hex[:12]}"
    conn = psycopg.connect(pg_url)
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")
    conn.commit()
    store.migrate(conn)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


def _single_tag(conn, formats: tuple[str, ...]) -> str:
    return f"""SELECT k.canonical AS skill, q.id, q.difficulty FROM kg_edges e
               JOIN kg_skill_canonical k ON k.skill = e.dst JOIN kg_questions q ON q.id = e.src
               WHERE e.type = 'tests' AND q.difficulty IS NOT NULL
                 AND q.format IN ({', '.join(repr(f) for f in formats)})
                 AND e.src IN (SELECT src FROM kg_edges WHERE type = 'tests' GROUP BY src HAVING count(*) = 1)"""


@pytest.fixture(scope="session")
def bank(pg_url) -> dict:
    """A real skill with at least 6 open and 6 MCQ questions that test only it, and a real prerequisite pair.
    Chosen by query, so the tests follow the graph as it changes."""
    with psycopg.connect(pg_url) as c:
        skill = c.execute(f"""SELECT o.skill FROM ({_single_tag(c, ('numeric', 'short', 'long'))}) o
                              JOIN ({_single_tag(c, ('mcq',))}) m ON m.skill = o.skill
                              GROUP BY o.skill HAVING count(DISTINCT o.id) >= 6 AND count(DISTINCT m.id) >= 6
                              ORDER BY o.skill LIMIT 1""").fetchone()
        assert skill, "no skill with 6 open and 6 MCQ single-skill questions in the graph"
        skill = skill[0]
        opens = [r[0] for r in c.execute(f"SELECT id FROM ({_single_tag(c, ('numeric', 'short', 'long'))}) t "
                                         "WHERE skill = %s ORDER BY difficulty, id", (skill,))]
        mcqs = [r[0] for r in c.execute(f"SELECT id FROM ({_single_tag(c, ('mcq',))}) t "
                                        "WHERE skill = %s ORDER BY difficulty, id", (skill,))]
        course = c.execute("""SELECT c.course_id FROM kg_skill_canonical k JOIN kg_node_courses c ON c.node_id = k.skill
                              JOIN kg_courses kc ON kc.id = c.course_id
                              WHERE k.canonical = %s ORDER BY 1 LIMIT 1""", (skill,)).fetchone()[0]
        open_skills = _single_tag(c, ('numeric', 'short', 'long'))
        pair = c.execute(f"""SELECT ks.canonical, kd.canonical FROM kg_edges r
                             JOIN kg_skill_canonical ks ON ks.skill = r.src
                             JOIN kg_skill_canonical kd ON kd.skill = r.dst
                             WHERE r.type = 'requires' AND ks.canonical <> kd.canonical
                               AND kd.canonical IN (SELECT skill FROM ({open_skills}) t)
                             ORDER BY 1, 2 LIMIT 1""").fetchone()
        pre_q = [r[0] for r in c.execute(f"SELECT id FROM ({_single_tag(c, ('numeric', 'short', 'long'))}) t "
                                         "WHERE skill = %s ORDER BY difficulty, id", (pair[1],))]
        multi = c.execute("""SELECT e.src FROM kg_edges e JOIN kg_questions q ON q.id = e.src
                             WHERE e.type = 'tests' AND q.difficulty IS NOT NULL GROUP BY e.src
                             HAVING count(DISTINCT e.dst) = 2 ORDER BY e.src LIMIT 1""").fetchone()[0]
    return {"skill": skill, "open": opens, "mcq": mcqs, "course": course, "skill_with_prereq": pair[0],
            "prereq": pair[1], "prereq_open": pre_q, "multi_tag_question": multi}
