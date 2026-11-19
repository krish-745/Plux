import re
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from .config import get_settings

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


def connect(autocommit: bool = False) -> psycopg.Connection:
    return psycopg.connect(get_settings().database_url, autocommit=autocommit)


_conn: psycopg.Connection | None = None
_cursor = None  # an app's own cursor factory (use_cursor), e.g. the prototype's per-thread connection


def use(conn: psycopg.Connection | None) -> None:
    """Make retrieval (kb.retrieve, kb.sources) read through this open connection; None goes back to DATABASE_URL."""
    global _conn
    _conn = conn


def use_cursor(factory) -> None:
    """Make retrieval read through an app's own cursor context manager (it must yield dict rows); None undoes it."""
    global _cursor
    _cursor = factory


@contextmanager
def cursor():
    """A dict-row cursor: from use_cursor()'s factory, else on the connection set by use(), else one autocommit
    connection to DATABASE_URL."""
    global _conn
    if _cursor is not None:
        with _cursor() as cur:
            yield cur
        return
    if _conn is None or _conn.closed:
        _conn = connect(autocommit=True)
    with _conn.cursor(row_factory=dict_row) as cur:
        yield cur


def migrate(conn: psycopg.Connection) -> list[str]:
    """Apply migrations/*.sql in order. Every file is written to be re-runnable."""
    applied = []
    for f in sorted(MIGRATIONS.glob("*.sql")):
        conn.execute(f.read_text(encoding="utf-8"))
        applied.append(f.name)
    conn.commit()
    return applied


def clean_title(rel_path: str) -> str:
    name = Path(rel_path.split("!/")[-1]).stem
    return re.sub(r"^(\d{13}[-_])+", "", name).strip()
