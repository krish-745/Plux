"""Database tests run in their own database, kb_test, never in the dev database kb: they drop the schema, and kb holds
the loaded graphs (cs, founder, design). kb_test is created fresh once per run on the same server; tests skip when it is down."""
import pytest

ADMIN = "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"  # not localhost: on Windows it tries IPv6 first and stalls
TEST_DSN = "host=127.0.0.1 port=5432 dbname=kb_test user=kb password=kb"


@pytest.fixture(scope="session")
def test_dsn():
    psycopg = pytest.importorskip("psycopg")
    try:
        admin = psycopg.connect(ADMIN, autocommit=True, connect_timeout=3)
    except Exception:
        pytest.skip("database not running")
    with admin:
        admin.execute("DROP DATABASE IF EXISTS kb_test WITH (FORCE)")
        admin.execute("CREATE DATABASE kb_test")
    with psycopg.connect(TEST_DSN, autocommit=True) as c:
        c.execute("CREATE EXTENSION IF NOT EXISTS age")  # the server's search_path names ag_catalog, which a new database lacks
    yield TEST_DSN
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute("DROP DATABASE IF EXISTS kb_test WITH (FORCE)")
