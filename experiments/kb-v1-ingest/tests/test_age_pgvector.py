"""Spike check: AGE and pgvector coexist in one database. Needs `docker compose -f compose.kb.yaml up -d db`."""
import os

import pytest

psycopg = pytest.importorskip("psycopg")
URL = os.environ.get("DATABASE_URL", "postgresql://kb:kb@localhost:5432/kb")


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


def test_age_cypher_and_fts(conn):
    conn.execute("CREATE EXTENSION IF NOT EXISTS age")
    conn.execute("LOAD 'age'")
    conn.execute('SET search_path = ag_catalog, "$user", public')
    conn.execute("SELECT drop_graph('spike_g', true)") if conn.execute(
        "SELECT 1 FROM ag_graph WHERE name='spike_g'").fetchone() else None
    conn.execute("SELECT create_graph('spike_g')")
    conn.execute("SELECT * FROM cypher('spike_g', $$ CREATE (:C {code:'CS2101'})-[:REQUIRES]->(:C {code:'CS1101'}) $$) AS (a agtype)")
    rows = conn.execute(
        "SELECT * FROM cypher('spike_g', $$ MATCH (a)-[:REQUIRES]->(b) RETURN b.code $$) AS (c agtype)").fetchall()
    assert str(rows[0][0]) == '"CS1101"'
    n = conn.execute("SELECT to_tsvector('english','recursion and big o') @@ plainto_tsquery('recursion')").fetchone()[0]
    assert n is True
