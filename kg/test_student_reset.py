"""Student-item reset, seed export, and Source behavior (T076)."""
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))


DB = "kb_test_t076_db"
ADMIN = "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"
DSN = f"host=127.0.0.1 port=5432 dbname={DB} user=kb password=kb"


@pytest.fixture
def conn():
    psycopg = pytest.importorskip("psycopg")
    try:
        admin = psycopg.connect(ADMIN, autocommit=True, connect_timeout=3)
    except Exception:
        pytest.skip("database not running")
    with admin:
        admin.execute(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {DB}")
    from kb.db import migrate
    c = psycopg.connect(DSN)
    migrate(c)
    yield c
    c.close()
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)")


def add_student_item(c, graph="design"):
    c.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('skill_fixture', 'skill', 'internal', %s) ON CONFLICT (id) DO NOTHING", (graph,))
    c.execute("INSERT INTO kg_skills (id, name) VALUES ('skill_fixture', 'Fixture skill') ON CONFLICT (id) DO NOTHING")
    c.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('s_fixture', 'question', 'student', %s)", (graph,))
    c.execute("INSERT INTO kg_questions (id, kind, source, format, question_text) VALUES ('s_fixture', 'question', 'student', 'mcq', 'Fixture question')")
    c.execute("INSERT INTO kg_answers (question_id, options, answer, solution) VALUES ('s_fixture', ARRAY['A','B','C','D'], 'A', 'Fixture solution')")
    c.execute("INSERT INTO kg_answer_grading (question_id, checked_by) VALUES ('s_fixture', 'admin')")
    c.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES ('s_fixture', 'skill_fixture', 'tests', 1.0)")
    c.execute("INSERT INTO bank_submissions (id, graph, format, question_text, answer, status, question_id) VALUES ('00000000-0000-0000-0000-000000000076', %s, 'mcq', 'Fixture question', 'A', 'approved', 's_fixture')", (graph,))
    c.execute("INSERT INTO bank_submission_authors (submission_id, student_id) VALUES ('00000000-0000-0000-0000-000000000076', 'fixture-student')")
    c.commit()


def test_reset_removes_student_items_and_queue(conn):
    import load_pg
    add_student_item(conn)
    load_pg._clear_student_submissions(conn, ["design"])
    load_pg._clear(conn, True, "design")
    assert conn.execute("SELECT count(*) FROM bank_submissions WHERE graph = 'design'").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM kg_nodes WHERE id = 's_fixture'").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM kg_answers WHERE question_id = 's_fixture'").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM kg_answer_grading WHERE question_id = 's_fixture'").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM kg_edges WHERE src = 's_fixture'").fetchone()[0] == 0


def test_reset_ok_without_021_tables(conn):
    import load_pg
    conn.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('old_fixture', 'skill', 'internal', 'design')")
    conn.execute("INSERT INTO kg_skills (id, name) VALUES ('old_fixture', 'Old fixture')")
    conn.execute("DROP TABLE bank_submission_authors, bank_submissions")
    conn.commit()
    load_pg._clear_student_submissions(conn, ["design"])
    load_pg._clear(conn, True, "design")
    assert conn.execute("SELECT to_regclass('bank_submissions')").fetchone()[0] is None
    assert conn.execute("SELECT count(*) FROM kg_nodes WHERE id = 'old_fixture'").fetchone()[0] == 0


def test_export_skips_student_items(conn):
    import load_pg
    conn.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('skill_fixture', 'skill', 'internal', 'design')")
    conn.execute("INSERT INTO kg_skills (id, name) VALUES ('skill_fixture', 'Fixture skill') ON CONFLICT (id) DO NOTHING")
    conn.commit()
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        baseline, exported = Path(tmp) / "baseline", Path(tmp) / "with-student"
        load_pg.export_seed(conn, baseline)
        add_student_item(conn)
        load_pg.export_seed(conn, exported)
        files = sorted(p.relative_to(baseline) for p in baseline.rglob("*.json"))
        assert files == sorted(p.relative_to(exported) for p in exported.rglob("*.json"))
        assert all((baseline / f).read_bytes() == (exported / f).read_bytes() for f in files)
        assert b"s_fixture" not in (exported / "design" / "kg_nodes.json").read_bytes()


def test_source_label_is_student(conn):
    from kb import db, sources
    add_student_item(conn)
    db.use(conn)
    try:
        source = sources.source_of("s_fixture")
    finally:
        db.use(None)
    assert source["kind"] == "student"
    assert source["label"] == "Written by a student, reviewed by admin"
    assert source["recorded"] is True
    assert not any(source[k] for k in ("course_code", "exam", "year", "number", "pages", "url", "licence", "from", "doc_sha"))


def test_unknown_source_still_pyq(conn):
    from kb import db, sources
    conn.execute("ALTER TABLE kg_questions DROP CONSTRAINT kg_questions_source_check")
    conn.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('unknown_fixture', 'question', 'internal', 'design')")
    conn.execute("INSERT INTO kg_questions (id, kind, source, format) VALUES ('unknown_fixture', 'question', 'mystery', 'short')")
    conn.commit()
    db.use(conn)
    try:
        source = sources.source_of("unknown_fixture")
    finally:
        db.use(None)
    assert source["kind"] == "pyq" and source["recorded"] is False

