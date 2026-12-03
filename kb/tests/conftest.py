"""Database tests run in their own database, kb_test, never in the dev database kb: they drop the schema, and kb holds
the loaded graphs (cs, founder, design). kb_test is created fresh once per run on the same server; tests skip when it is down."""
import os
import re

import pytest

# not localhost: on Windows it tries IPv6 first and stalls. KB_TEST_ADMIN / KB_TEST_DSN point them at another server
# (6.4: the one `funda` database, e.g. host=db ... user=funda inside the compose network).
ADMIN = os.environ.get("KB_TEST_ADMIN") or "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"
# KB_TEST_DB: another name, so two sessions running the tests at once don't drop each other's database
_dsn_db = re.search(r"dbname=(\w+)", os.environ.get("KB_TEST_DSN") or "")
TEST_DB = os.environ.get("KB_TEST_DB") or (_dsn_db.group(1) if _dsn_db else "kb_test")
TEST_DSN = os.environ.get("KB_TEST_DSN") or f"host=127.0.0.1 port=5432 dbname={TEST_DB} user=kb password=kb"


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
