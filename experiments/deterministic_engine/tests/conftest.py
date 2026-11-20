from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.config import ROOT
from app.db import make_engine
from app.graph.store import GraphStore
from app.seed import reset

SEED = ROOT / "seed"


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("db") / "template.db"
    reset(make_engine(f"sqlite:///{path}"), SEED)
    return path


@pytest.fixture
def engine(seeded_template: Path, tmp_path: Path) -> Engine:
    """A fresh copy of the seeded database for each test."""
    path = tmp_path / "test.db"
    path.write_bytes(seeded_template.read_bytes())
    return make_engine(f"sqlite:///{path}")


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as s:
        yield s


@pytest.fixture
def graph(session: Session) -> GraphStore:
    return GraphStore.from_session(session)
