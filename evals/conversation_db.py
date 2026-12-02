"""Shared setup for the conversation-layer evals (compaction, memory): their own database, `funda_conv`, so the demo
data and the test database are never touched. The graph seed loads once into it, then stays."""

from __future__ import annotations

import os
import re
import tempfile

DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"


def setup(real: bool = False, fake: bool = False, *, test_db: str | None = None):
    """Start the app in-process against the conversation DB or a dedicated test DB."""
    import psycopg
    from psycopg import sql

    if test_db is not None and not re.fullmatch(r"funda_test_[a-z0-9_]+", test_db):
        raise ValueError("Use a disposable database named funda_test_<suffix>.")
    database = test_db or "funda_conv"
    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (database,)).fetchone():
            c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/" + database
    os.environ["P1_DATA_DIR"] = os.environ.get("P1_DATA_DIR") or tempfile.mkdtemp(prefix="conv-")
    os.environ["FUNDA_TRACING"] = "off"
    os.environ["P1_JOBS_WORKER"] = "0"  # the eval runs jobs itself, so every fold is counted
    if not real:
        os.environ["LLM_MODEL"] = ""
        os.environ["LLM_FAKE"] = "1" if fake else ""  # fake: the fake model and embedder, no key spent
    from fastapi.testclient import TestClient

    from prototype.api.main import app

    return TestClient(app)
