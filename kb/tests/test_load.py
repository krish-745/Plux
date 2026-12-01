"""Loader tests against the test database kb_test (tests/conftest.py; skipped when the server is down)."""
import pandas as pd
import pytest

psycopg = pytest.importorskip("psycopg")
from kb.db import migrate  # noqa: E402
from kb.load import load_documents  # noqa: E402


@pytest.fixture()
def conn(test_dsn):
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    yield c
    c.close()


def test_migrations_rerunnable(conn):
    assert migrate(conn)


def test_documents_idempotent(conn, monkeypatch):
    import codes

    monkeypatch.setattr(codes, "table", lambda: {"CS1101": "CSX01"})
    inv = pd.DataFrame([{"sha256": "a" * 64, "rel_path": "s/1770000000000-x.pdf", "doc_type": "PYQ",
                         "bucket": "structured", "department": "CS", "course_code": "CS1101",
                         "course_raw": None, "exam_year": None, "semester": None, "exam_kind": None,
                         "pdf_pages": 3, "canonical": True, "exclude_reason": None, "error": None}])
    load_documents(conn, inv)
    load_documents(conn, inv)
    assert conn.execute("SELECT count(*), min(title) FROM documents").fetchone() == (1, "x")
    # course codes are stored as aliases, never the real code
    code = conn.execute("SELECT course_code FROM documents").fetchone()[0]
    assert code == "CSX01"

