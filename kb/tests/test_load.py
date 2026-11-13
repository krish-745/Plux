"""Loader tests against the dev database (skipped when it is not running)."""
import json

import pandas as pd
import pytest

psycopg = pytest.importorskip("psycopg")
from kb.db import migrate  # noqa: E402
from kb.load import load_courses, load_documents  # noqa: E402


@pytest.fixture()
def conn():
    try:
        c = psycopg.connect("host=127.0.0.1 port=5432 dbname=kb user=kb password=kb", connect_timeout=3)
    except Exception:
        pytest.skip("database not running")
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    yield c
    c.close()


def test_migrations_rerunnable(conn):
    assert migrate(conn)


def test_course_import_idempotent_and_no_instructor(conn, tmp_path):
    f = tmp_path / "courses.json"
    f.write_text(json.dumps({"data": [{"id": 1, "courseCode": "CS1101", "name": "Foundations ", "credits": "4",
                                       "description": "d", "academicYear": 1, "allowedBranch": [],
                                       "instructor": "Someone"}]}))
    assert load_courses(conn, f) == 1
    assert load_courses(conn, f) == 1
    assert conn.execute("SELECT count(*) FROM courses").fetchone()[0] == 1
    assert conn.execute("SELECT code FROM courses").fetchone()[0][2] == "X"  # alias, not CS1101
    cols = [r[0] for r in conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name='courses'")]
    assert not any("instructor" in c for c in cols)


def test_documents_idempotent(conn):
    inv = pd.DataFrame([{"sha256": "a" * 64, "rel_path": "s/1770000000000-x.pdf", "doc_type": "PYQ",
                         "bucket": "structured", "department": "CS", "course_code": "CS1101",
                         "course_raw": None, "exam_year": None, "semester": None, "exam_kind": None,
                         "pdf_pages": 3, "canonical": True, "exclude_reason": None, "error": None}])
    load_documents(conn, inv)
    load_documents(conn, inv)
    assert conn.execute("SELECT count(*), min(title) FROM documents").fetchone() == (1, "x")
    # course codes are stored as aliases, never the real code
    code = conn.execute("SELECT course_code FROM documents").fetchone()[0]
    assert code != "CS1101" and code[2] == "X"

