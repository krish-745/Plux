"""Database tests run in their own database, kb_test, never in the dev database kb: they drop the schema, and kb holds
the loaded graphs (cs, founder, design). kb_test is created fresh once per run on the same server; tests skip when it is down."""
import os

import pytest

ADMIN = "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"  # not localhost: on Windows it tries IPv6 first and stalls
# KB_TEST_DB: another name, so two sessions running the tests at once don't drop each other's database
TEST_DB = os.environ.get("KB_TEST_DB", "kb_test")
TEST_DSN = f"host=127.0.0.1 port=5432 dbname={TEST_DB} user=kb password=kb"


@pytest.fixture(scope="session")
def test_dsn():
    psycopg = pytest.importorskip("psycopg")
    try:
        admin = psycopg.connect(ADMIN, autocommit=True, connect_timeout=3)
    except Exception:
        pytest.skip("database not running")
    with admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {TEST_DB}")
    yield TEST_DSN
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
