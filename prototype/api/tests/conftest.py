"""Contract tests run against a separate Postgres database (funda_test) and a temporary engine store, so they never
touch the dev data. They need the compose `db` service up (docker compose -f prototype/compose.yaml up -d db).
No model is configured: every reply falls back to its template, and the egress test stubs the transport itself."""

from __future__ import annotations

import os

import psycopg
import pytest

BASE = os.environ.get("P1_TEST_DB_ADMIN", "postgresql://funda:funda@127.0.0.1:5433/funda")
TEST_URL = BASE.rsplit("/", 1)[0] + "/funda_test"


def _db_up() -> bool:
    try:
        with psycopg.connect(BASE, connect_timeout=3, autocommit=True) as c:
            if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_test'").fetchone():
                c.execute("CREATE DATABASE funda_test")
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    if not _db_up():
        pytest.skip("Postgres not running: docker compose -f prototype/compose.yaml up -d db")
    os.environ["DATABASE_URL"] = TEST_URL
    os.environ["P1_DATA_DIR"] = str(tmp_path_factory.mktemp("p1data"))
    os.environ["LLM_MODEL"] = ""  # templates only; the egress test stubs litellm itself
    from fastapi.testclient import TestClient

    from prototype.api import engine, llm
    from prototype.api.main import app

    engine._world = None
    llm._llm, llm._preflight = None, None
    with TestClient(app) as c:
        c.post("/api/admin/reset")
        yield c
