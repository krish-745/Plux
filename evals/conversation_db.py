"""Shared setup for the conversation-layer evals (compaction, memory): their own database, `funda_conv`, so the demo
data and the test database are never touched. The graph seed loads once into it, then stays."""

from __future__ import annotations

import os
import tempfile

DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"


def setup(real: bool = False, fake: bool = False):
    """Point the app at funda_conv, start it in-process, and return a TestClient (with the app's lifespan)."""
    import psycopg

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_conv'").fetchone():
            c.execute("CREATE DATABASE funda_conv")
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/funda_conv"
    os.environ["P1_DATA_DIR"] = os.environ.get("P1_DATA_DIR") or tempfile.mkdtemp(prefix="conv-")
    os.environ["FUNDA_TRACING"] = "off"
    os.environ["P1_JOBS_WORKER"] = "0"  # the eval runs jobs itself, so every fold is counted
    if not real:
        os.environ["LLM_MODEL"] = ""
        os.environ["LLM_FAKE"] = "1" if fake else ""  # fake: the fake model and embedder, no key spent
    from fastapi.testclient import TestClient

    from prototype.api.main import app

    return TestClient(app)
