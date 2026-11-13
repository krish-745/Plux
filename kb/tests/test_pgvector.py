"""The database extensions the graph needs: pgvector (vector and halfvec) and full-text search. No AGE: graph queries are recursive SQL (I-403). Needs `docker compose -f compose.kb.yaml up -d db`."""
import os

import pytest

psycopg = pytest.importorskip("psycopg")
URL = os.environ.get("DATABASE_URL", "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb")


@pytest.fixture(scope="module")
def conn():
    try:
        c = psycopg.connect(URL, autocommit=True, connect_timeout=3)
    except Exception:
        pytest.skip("database not running")
    yield c
    c.close()


def test_pgvector_query(conn):
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.execute("DROP TABLE IF EXISTS _v")
    conn.execute("CREATE TABLE _v (id int, e vector(3))")
    conn.execute("INSERT INTO _v VALUES (1,'[1,0,0]'),(2,'[0,1,0]')")
    row = conn.execute("SELECT id FROM _v ORDER BY e <=> '[0.9,0.1,0]' LIMIT 1").fetchone()
    assert row[0] == 1


def test_halfvec_and_fts(conn):
    conn.execute("DROP TABLE IF EXISTS _h")
    conn.execute("CREATE TABLE _h (id int, e halfvec(3))")
    conn.execute("INSERT INTO _h VALUES (1,'[1,0,0]'),(2,'[0,1,0]')")
    row = conn.execute("SELECT id FROM _h ORDER BY e <=> '[0.9,0.1,0]'::halfvec LIMIT 1").fetchone()
    assert row[0] == 1
    n = conn.execute("SELECT to_tsvector('english','recursion and big o') @@ plainto_tsquery('recursion')").fetchone()[0]
    assert n is True
