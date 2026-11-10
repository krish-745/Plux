import re
from pathlib import Path

import psycopg

from .config import get_settings

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


def connect(autocommit: bool = False) -> psycopg.Connection:
    return psycopg.connect(get_settings().database_url, autocommit=autocommit)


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
