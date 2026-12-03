"""Contract tests run against a separate Postgres database (funda_test) and a temporary engine store, so they never
touch the dev data. They need the compose `db` service up (docker compose -f prototype/compose.yaml up -d db).
No model is configured: every reply falls back to its template, and the egress test stubs the transport itself."""

from __future__ import annotations

import os

# D015: keys in prototype/.env must never turn tracing on under test; the egress test must see only the provider.
# Set before any app import, so config._load_dotenv's setdefault can't override it.
os.environ["FUNDA_TRACING"] = "off"
os.environ["P1_JOBS_WORKER"] = "0"  # Part 2 §2.9: tests run background jobs with jobs.run_pending()
for _k in [k for k in os.environ if k.startswith("LANGFUSE_")]:
    del os.environ[_k]

import psycopg  # noqa: E402
import pytest  # noqa: E402

# host: the compose db on 5433; inside the api container: its own DATABASE_URL (db:5432), so tests never skip there
BASE = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5433/funda"
TEST_DB = os.environ.get("P1_TEST_DB", "funda_test")  # parallel runs (worktrees) each set their own name
TEST_URL = BASE.rsplit("/", 1)[0] + "/" + TEST_DB
# Point the app at the test database as soon as tests load, not only inside the client fixture: a test that opens a
# connection before the fixture runs would otherwise reach the shared `funda` database and keep that connection for
# later tests on its thread (found 3 Dec by lane S1-reset). Before the fixture creates the test database, such a
# connection fails instead of writing to `funda`.
os.environ["DATABASE_URL"] = TEST_URL


def _db_up() -> bool:
    try:
        with psycopg.connect(BASE, connect_timeout=3, autocommit=True) as c:
            if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (TEST_DB,)).fetchone():
                c.execute(f"CREATE DATABASE {TEST_DB}")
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
    os.environ["EMBEDDING_MODEL"] = ""  # no embedding thread or query embedding in tests: search runs on word match
    from fastapi.testclient import TestClient

    from prototype.api import engine, llm
    from prototype.api.main import app

    engine._world = None
    llm._llm, llm._preflight = None, None
    with TestClient(app) as c:
        c.post("/api/admin/reset")
        yield c


@pytest.fixture(scope="module")
def preset_d019(client):
    """For tests written against the D019 preset (trusted fast-K proof). The base default is d017 and the Adobe eval
    harness sets P1_PRESET=d019 for its own run (evals/adobe.py), so a plain pytest run needs this: build the engine
    world under d019 for this module, then put d017 back so other files see the default."""
    from prototype.api import engine

    old = os.environ.get("P1_PRESET")
    os.environ["P1_PRESET"] = "d019"
    engine._world = None
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("P1_PRESET", None)
        else:
            os.environ["P1_PRESET"] = old
        engine._world = None
