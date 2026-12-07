"""Fixtures for the planner's own tests: the seeded sample database, one fresh copy per test.

Alembic reads the database URL through configparser, which chokes on the percent-escapes a Windows
temp path gets. We hand it an escaped copy here, so the tests run the same on every machine.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import Engine
from sqlalchemy.orm import Session

import app.seed as seed_module
from app.config import ROOT
from app.db import make_engine
from app.graph.store import GraphStore

SEED = ROOT / "seed"


def _alembic_config(engine: Engine) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", engine.url.render_as_string(hide_password=False).replace("%", "%%"))
    return cfg


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("db") / "template.db"
    mp = pytest.MonkeyPatch()
    mp.setattr(seed_module, "alembic_config", _alembic_config)
    try:
        seed_module.reset(make_engine(f"sqlite:///{path.as_posix()}"), SEED)
    finally:
        mp.undo()
    return path


@pytest.fixture
def engine(seeded_template: Path, tmp_path: Path) -> Engine:
    path = tmp_path / "test.db"
    path.write_bytes(seeded_template.read_bytes())
    return make_engine(f"sqlite:///{path.as_posix()}")


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as s:
        yield s


@pytest.fixture
def graph(session: Session) -> GraphStore:
    return GraphStore.from_session(session)
