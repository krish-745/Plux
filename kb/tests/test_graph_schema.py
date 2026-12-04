"""Migration 004 (kg/SCHEMA.md, Postgres section) against the test database kb_test (tests/conftest.py; skipped when the server is down)."""
import pytest

psycopg = pytest.importorskip("psycopg")
from kb.db import migrate  # noqa: E402


@pytest.fixture()
def conn(test_dsn):
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    yield c
    c.rollback()
    c.close()


def node(conn, id, kind):
    conn.execute("INSERT INTO kg_nodes (id, kind) VALUES (%s, %s)", (id, kind))


def edge(conn, src, dst, type, w=None):
    conn.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, %s, %s)", (src, dst, type, w))


def tree(conn):
    """Two courses share one topic (a `ref`); skill b requires skill a."""
    for cid, sem in (("CS1201", 2), ("CS2101", 3)):
        node(conn, cid, "course")
        conn.execute("INSERT INTO kg_courses (id, name, course_code, programmes, semester, course_type, credits, has_lab)"
                     " VALUES (%s, 'x', %s, '{cse}', %s, 'Core', 4, false)", (cid, cid, sem))
    node(conn, "asymptotics", "topic")
    conn.execute("INSERT INTO kg_topics (id, name) VALUES ('asymptotics', 'Asymptotic notations')")
    for s in ("a", "b"):
        node(conn, s, "skill")
        conn.execute("INSERT INTO kg_skills (id, name) VALUES (%s, %s)", (s, s))
        edge(conn, s, "asymptotics", "part_of", 0.5)
    edge(conn, "asymptotics", "CS1201", "part_of")
    edge(conn, "asymptotics", "CS2101", "part_of")
    edge(conn, "b", "a", "requires")


def test_rerunnable(conn):
    assert "004_graph.sql" in migrate(conn)


def test_shared_node_belongs_to_both_courses(conn):
    tree(conn)
    rows = conn.execute("SELECT course_id FROM kg_node_courses WHERE node_id = 'a' ORDER BY 1").fetchall()
    assert [r[0] for r in rows] == ["CS1201", "CS2101"]


def test_goal_needs_skills(conn):
    tree(conn)
    node(conn, "goal_software_engineer", "goal")
    conn.execute("INSERT INTO kg_goals (id, name) VALUES ('goal_software_engineer', 'Software engineer')")
    edge(conn, "goal_software_engineer", "a", "needs", 1.0)
    edge(conn, "goal_software_engineer", "b", "needs", 0.4)
    rows = conn.execute("SELECT dst FROM kg_edges WHERE src = 'goal_software_engineer' AND type = 'needs' ORDER BY w DESC").fetchall()
    assert rows == [("a",), ("b",)]


def test_recursive_prerequisites(conn):
    tree(conn)
    rows = conn.execute("""
        WITH RECURSIVE pre(id) AS (
            SELECT dst FROM kg_edges WHERE src = 'b' AND type = 'requires'
            UNION SELECT e.dst FROM kg_edges e JOIN pre ON e.src = pre.id AND e.type = 'requires')
        SELECT id FROM pre""").fetchall()
    assert rows == [("a",)]


@pytest.mark.parametrize("sql", [
    "INSERT INTO kg_skills (id, name) VALUES ('n1', 'x')",                       # n1 is a note node, not a skill
    "INSERT INTO kg_edges (src, dst, type) VALUES ('a', 'missing', 'requires')",  # unknown end
    "INSERT INTO kg_edges (src, dst, type) VALUES ('b', 'a', 'requires')",        # duplicate edge
    "INSERT INTO kg_edges (src, dst, type, w) VALUES ('a', 'b', 'covers', 1.5)",  # weight above 1
    "INSERT INTO kg_edges (src, dst, type) VALUES ('a', 'b', 'is_a')",            # unknown edge type
    "INSERT INTO kg_questions (id, kind, source, format, difficulty) VALUES ('q1', 'question', 'pyq', 'mcq', 11)",
    "INSERT INTO kg_questions (id, kind, source, format) VALUES ('q1', 'question', 'scraped', 'mcq')",
])
def test_rejects(conn, sql):
    tree(conn)
    node(conn, "n1", "note")
    node(conn, "q1", "question")
    with pytest.raises(psycopg.errors.IntegrityError):
        conn.execute(sql)


def test_question_stem_source_and_note(conn):
    tree(conn)
    doc = conn.execute("INSERT INTO documents (sha256, bucket) VALUES ('s', 'kg_seed') RETURNING id").fetchone()[0]
    node(conn, "st1", "stem")
    node(conn, "q1", "question")
    conn.execute("INSERT INTO kg_questions (id, kind) VALUES ('st1', 'stem')")
    conn.execute("INSERT INTO kg_questions (id, kind, source, format, difficulty, stem_id)"
                 " VALUES ('q1', 'question', 'pyq', 'long', 7, 'st1')")
    conn.execute("INSERT INTO kg_question_sources (question_id, document_id, exam, year, number, marks, paper_marks)"
                 " VALUES ('q1', %s, 'ESE', 2023, '2a', 5, 50)", (doc,))
    edge(conn, "q1", "a", "tests", 1)
    # a tutorial question has a source row too, without exam or marks
    node(conn, "t1", "question")
    conn.execute("INSERT INTO kg_questions (id, kind, source, format) VALUES ('t1', 'question', 'tutorial', 'short')")
    conn.execute("INSERT INTO kg_question_sources (question_id, document_id, number) VALUES ('t1', %s, '3')", (doc,))
    # answers: every row has an answer key; a question with none has no row
    conn.execute("INSERT INTO kg_answers (question_id, options, answer, solution)"
                 " VALUES ('q1', '{A,B,C,D}', 'B', 'because')")
    conn.execute("SAVEPOINT s")
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute("INSERT INTO kg_answers (question_id) VALUES ('t1')")
    conn.execute("ROLLBACK TO SAVEPOINT s")
    node(conn, "n1", "note")
    conn.execute("INSERT INTO kg_notes (id, name, document_id, pages, note_text)"
                 " VALUES ('n1', 'Big O', %s, '{3,4}', 'big o bounds growth')", (doc,))
    conn.execute("SAVEPOINT s")
    with pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute("INSERT INTO kg_notes (id, name) VALUES ('n1', 'no file')")
    conn.execute("ROLLBACK TO SAVEPOINT s")
    assert conn.execute("SELECT id FROM kg_notes WHERE note_text LIKE '%bounds%'").fetchone() == ("n1",)
    # deleting a node removes its row and its edges (what --reset relies on)
    conn.execute("DELETE FROM kg_nodes WHERE id = 'n1'")
    assert conn.execute("SELECT count(*) FROM kg_notes WHERE id = 'n1'").fetchone()[0] == 0


def test_programme_slots(conn):
    """Migration 009: a programme's elective slots; deleting a course drops it from its slots."""
    tree(conn)
    conn.execute("UPDATE kg_courses SET ltpc = '3-0-2-4' WHERE id = 'CS2101'")
    conn.execute("INSERT INTO kg_programme_slots (programme, slot, course_id, graph) VALUES"
                 " ('cse', 'DE-I', 'CS1201', 'cs'), ('cse', 'DE-I', 'CS2101', 'cs')")
    assert conn.execute("SELECT course_id FROM kg_programme_slots s JOIN kg_courses k ON k.id = s.course_id"
                        " WHERE slot = 'DE-I' AND k.ltpc IS NOT NULL").fetchall() == [("CS2101",)]
    conn.execute("SAVEPOINT s")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        conn.execute("INSERT INTO kg_programme_slots VALUES ('cse', 'DE-I', 'nope', 'cs')")
    conn.execute("ROLLBACK TO SAVEPOINT s")
    conn.execute("DELETE FROM kg_nodes WHERE id = 'CS1201'")
    assert conn.execute("SELECT count(*) FROM kg_programme_slots").fetchone()[0] == 1


# --- Graphs can't merge (kb/migrations/010): the database refuses an edge across graphs, whoever writes it.

def gnode(conn, id, graph):
    conn.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'skill', %s)", (id, graph))


@pytest.mark.parametrize("src, dst", [("cs", "founder"), ("founder", "common"), ("me", "cs"), ("design", "founder"),
                                      ("common", "design")])
def test_cross_graph_edge_refused(conn, src, dst):
    gnode(conn, "s", src)
    gnode(conn, "d", dst)
    with pytest.raises(psycopg.errors.CheckViolation):
        edge(conn, "s", "d", "requires")


@pytest.mark.parametrize("src, dst, graph", [("cs", "common", "cs"), ("common", "cs", "cs"), ("me", "common", "me"),
                                             ("common", "common", "common"), ("founder", "founder", "founder")])
def test_allowed_edge_gets_its_graph(conn, src, dst, graph):
    gnode(conn, "s", src)
    gnode(conn, "d", dst)
    edge(conn, "s", "d", "requires")
    assert conn.execute("SELECT graph, src_graph, dst_graph FROM kg_edges").fetchone() == (graph, src, dst)


def test_moving_a_node_across_graphs_refused(conn):
    gnode(conn, "s", "cs")
    gnode(conn, "d", "common")
    edge(conn, "s", "d", "requires")
    with pytest.raises(psycopg.errors.CheckViolation):  # common -> founder would leave a cs edge into founder
        conn.execute("UPDATE kg_nodes SET graph = 'founder' WHERE id = 'd'")


def test_course_columns_migration(conn):
    """Migration 022: mode, semester_offered, source_locator, as_of, verified_by on kg_courses."""
    node(conn, "QQX01", "course")
    conn.execute(
        "INSERT INTO kg_courses (id, name, course_code, programmes, semester, course_type, credits, has_lab,"
        " mode, semester_offered, source_locator, as_of, verified_by)"
        " VALUES ('QQX01', 'Intro', 'QQX01', '{cse}', 3, 'Core', 3, false,"
        " 'not published', 'both', '<institute-host>/revised/qq', '2026-12-04', 'proposed')"
    )
    row = conn.execute(
        "SELECT mode, semester_offered, source_locator, as_of, verified_by FROM kg_courses WHERE id = 'QQX01'"
    ).fetchone()
    assert row == ("not published", "both", "<institute-host>/revised/qq", "2026-12-04", "proposed")
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE kg_courses SET semester_offered = 'invalid' WHERE id = 'QQX01'")
