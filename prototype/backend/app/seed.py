"""Load seed/*.csv into the database, and reset to seed state."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import JSON, Boolean, Engine, Float, Integer, func, inspect, select, text
from sqlalchemy.orm import Session

from app.config import ROOT
from app.models import AcademicCalendar, SEED_TABLES, Base, Student
from app.student_state import recompute_skill_state


def _convert(column: Any, raw: str) -> Any:
    if raw == "":
        return None
    kind = column.type
    if isinstance(kind, JSON):
        return json.loads(raw)
    if isinstance(kind, Boolean):
        return raw.strip().lower() in ("true", "1", "yes")
    if isinstance(kind, Integer):
        return int(raw)
    if isinstance(kind, Float):
        return float(raw)
    return raw


def read_csv(path: Path) -> list[dict[str, str]]:
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return list(csv.DictReader(lines))


def load_seed(session: Session, seed_dir: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for model in SEED_TABLES:
        table = model.__table__
        path = seed_dir / f"{table.name}.csv"
        if not path.exists():
            continue
        rows = read_csv(path)
        for row in rows:
            values = {k: _convert(table.c[k], v) for k, v in row.items() if k in table.c}
            values = {k: v for k, v in values.items() if v is not None}
            session.add(model(**values))
        session.flush()
        counts[table.name] = len(rows)
    for sid in session.scalars(select(Student.id).order_by(Student.id)):
        recompute_skill_state(session, sid)
    return counts


def alembic_config(engine: Engine) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", engine.url.render_as_string(hide_password=False).replace("%", "%%"))
    return cfg


def migrate(engine: Engine) -> None:
    with engine.begin() as conn:
        cfg = alembic_config(engine)
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


def drop_all(engine: Engine) -> None:
    Base.metadata.drop_all(engine)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))


def reset(engine: Engine, seed_dir: Path) -> dict[str, int]:
    """Drop, migrate, reseed. Same seed files give the same database."""
    drop_all(engine)
    migrate(engine)
    with Session(engine) as session:
        counts = load_seed(session, seed_dir)
        session.commit()
    return counts


def init(engine: Engine, seed_dir: Path) -> dict[str, int]:
    """Migrate; seed only if the database is empty (container start-up)."""
    migrate(engine)
    if "course" in inspect(engine).get_table_names():
        with Session(engine) as session:
            if session.execute(text("SELECT COUNT(*) FROM course")).scalar():
                # Existing installs need the newly added calendar on their first startup too.
                if session.scalar(select(func.count()).select_from(AcademicCalendar)) == 0:
                    path = seed_dir / "academic_calendar.csv"
                    if path.exists():
                        rows = read_csv(path)
                        table = AcademicCalendar.__table__
                        for row in rows:
                            values = {k: _convert(table.c[k], v) for k, v in row.items() if k in table.c}
                            values = {k: v for k, v in values.items() if v is not None}
                            session.add(AcademicCalendar(**values))
                        session.commit()
                        return {"academic_calendar": len(rows)}
                return {}
            counts = load_seed(session, seed_dir)
            session.commit()
            return counts
    return {}
