"""Give each learner replay its own disposable PostgreSQL database."""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from threading import RLock, local
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import quote, urlencode
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from prototype.api import admin_edit, db, engine, kg_read, llm


_NAME = re.compile(r"funda_t_cxr_[a-z0-9_]{1,49}")
_lock = RLock()


def is_replay_database(name: str) -> bool:
    return _NAME.fullmatch(name) is not None


def checkpoint_dsn(world: engine.World) -> str:
    source = conninfo_to_dict(world.store.db.dsn)
    active = conninfo_to_dict(os.environ.get("DATABASE_URL", ""))
    if source != active or not is_replay_database(source.get("dbname", "")):
        raise ValueError("Use the active funda_t_cxr_ database for the replay checkpoint")
    return world.store.db.dsn


def _admin_dsn() -> str:
    dsn = os.environ.get("P1_TEST_DB_ADMIN")
    if not dsn and (
        os.environ.get("P1_EVAL_DB") == os.environ.get("P1_TEST_DB") == "funda_t_cxr"
        and os.environ.get("LLM_FAKE") == "1"
    ):
        dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise ValueError("Set P1_TEST_DB_ADMIN to the disposable PostgreSQL server")
    return make_conninfo(dsn, dbname="postgres")


def close_connections() -> None:
    if connection := getattr(db._local, "conn", None):
        connection.close()
    if llm._llm is not None:
        llm._llm.door.store.close()
    if llm._budget_store is not None:
        llm._budget_store.close()


def _clear_bank_caches() -> None:
    kg_read._sources.cache_clear()
    kg_read.course_names.cache_clear()
    kg_read.skill_name.cache_clear()


@contextmanager
def replay_database(*, template_dsn: str | None = None):
    """Create a seed or clone a quiet checkpoint and bind eval reads and writes to it."""
    name = f"funda_t_cxr_{uuid4().hex}"
    identifier = sql.Identifier(name)
    create = sql.SQL("CREATE DATABASE {}").format(identifier)
    if template_dsn is None:
        admin_dsn = _admin_dsn()
    else:
        template = conninfo_to_dict(template_dsn).get("dbname", "")
        if not is_replay_database(template):
            raise ValueError("Replay checkpoints must use a funda_t_cxr_ test database")
        admin_dsn = make_conninfo(template_dsn, dbname="postgres")
        create += sql.SQL(" TEMPLATE {}").format(sql.Identifier(template))

    params = conninfo_to_dict(admin_dsn)
    params.pop("dbname")
    # Engine 2 checks for a PostgreSQL URL before opening its connection.
    dsn = f"postgresql:///{name}?{urlencode(params, quote_via=quote)}"
    with _lock, psycopg.connect(admin_dsn, autocommit=True) as admin:
        admin.execute(create)
        try:
            with (
                patch.dict(os.environ, DATABASE_URL=dsn, P1_TEST_DB=name, P1_TEST_DB_ADMIN=admin_dsn,
                           LLM_FAKE="1", LLM_API_KEY="", LLM_MODEL="", EMBEDDING_MODEL="", FUNDA_TRACING="off"),
                patch.object(db, "_local", local()),
                patch.object(engine, "_world", None),
                patch.object(kg_read, "_ROWS", None),
                patch.object(llm, "_llm", None),
                patch.object(llm, "_preflight", None),
                patch.object(llm, "_budget_store", None),
                patch.object(admin_edit, "_state", {"kg": None, "at": 0.0}),
            ):
                _clear_bank_caches()
                try:
                    yield dsn
                finally:
                    close_connections()
                    _clear_bank_caches()
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(identifier))


@contextmanager
def new_world(*, seed: bool = True):
    with TemporaryDirectory(prefix="funda-learner-replay-") as data_dir, patch.dict(os.environ, P1_DATA_DIR=data_dir):
        if seed:
            db.ensure_ready()
        kg_read.preload()
        with patch.object(engine, "_world", None):
            world = engine.world()
            try:
                admin_edit.sync(world, force=True)
                yield world
            finally:
                try:
                    world._stack.close()
                finally:
                    world.store.db.close()


@contextmanager
def seeded_database():
    """Load the baseline once. Each arm starts from an exact copy of it."""
    with replay_database() as dsn, patch.dict(os.environ, P1_STUDENTS="S026"):
        with new_world():
            pass
        close_connections()
        yield dsn
