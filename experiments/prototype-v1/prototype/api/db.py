"""Postgres: tech-1's graph schema and seed (kb/migrations, kg/load_pg.py), plus prototype 1's own tables.

The graph is loaded with tech-1's own `load_seed`, unchanged. Our tables are prefixed p1_ so they never
collide with the graph's.
"""

from __future__ import annotations

import importlib.util
import threading
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from prototype.api.config import ROOT, get_p1_settings

MIGRATIONS = ROOT / "kb" / "migrations"
SEED = ROOT / "kg" / "cs" / "seed" / "kg.seed.gz"

P1_SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_shown (
  student_id text NOT NULL,       -- "Just show me": the answer was revealed, so this question
  question_id text NOT NULL,      -- can't count as evidence again until the next week
  day double precision NOT NULL,
  PRIMARY KEY (student_id, question_id, day)
);
CREATE TABLE IF NOT EXISTS p1_clock (
  student_id text PRIMARY KEY,
  now_days double precision NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS p1_explanations (
  student_id text NOT NULL,
  version int NOT NULL,
  text text NOT NULL,
  source text NOT NULL,           -- llm | template
  detail jsonb,                   -- rejected tokens, error type, the model's text when rejected
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (student_id, version)
);
CREATE TABLE IF NOT EXISTS p1_turns (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  session_id text NOT NULL,
  role text NOT NULL,             -- student | professor
  text text NOT NULL,
  intent text,
  source text,                    -- rules | llm | template
  reply jsonb,
  latency_ms int,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_turns_student ON p1_turns (student_id, id);
CREATE TABLE IF NOT EXISTS p1_memory (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  fact text NOT NULL,
  source text NOT NULL DEFAULT 'you said',
  created_at timestamptz NOT NULL DEFAULT now()
);
-- Structured memory (6.1 professor/migrations/002_memory.sql, on p1_memory): one durable fact per row with a type,
-- a short kebab-case name (unique per student, so saving the same name updates), a one-line description that goes
-- into every turn's memory index, and a body read only when relevant. `fact` stays as the body, for old readers.
-- No names, roll numbers, grades or contact details: checked in code (prototype/api/memory.py). Re-runnable.
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS type text;
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS name text;
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS description text;
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS body text;
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS source_turn_id bigint;
ALTER TABLE p1_memory ADD COLUMN IF NOT EXISTS updated_at timestamptz NOT NULL DEFAULT now();
UPDATE p1_memory SET
  type = 'about',
  name = left(trim(both '-' from lower(regexp_replace(fact, '[^a-zA-Z0-9]+', '-', 'g'))), 50) || '-' || id,
  description = left(regexp_replace(fact, '\\s+', ' ', 'g'), 150),
  body = fact,
  source = CASE WHEN source = 'you said' THEN 'student' ELSE source END
WHERE name IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS p1_memory_student_name ON p1_memory (student_id, name);
-- The running summary of turns that left the recent window (compaction, 6.1 context.py). One per student, across
-- sessions; every turn stays in p1_turns, only what the model sees is shortened.
CREATE TABLE IF NOT EXISTS p1_conversation (
  student_id text PRIMARY KEY,
  summary text NOT NULL DEFAULT '',
  summary_upto bigint NOT NULL DEFAULT 0,     -- last p1_turns.id folded in
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS p1_flags (
  id bigserial PRIMARY KEY,
  student_id text,
  question_id text NOT NULL,
  reason text NOT NULL,
  note text,
  created_at timestamptz NOT NULL DEFAULT now()
);
"""

P1_TABLES = ("p1_clock", "p1_explanations", "p1_turns", "p1_memory", "p1_conversation", "p1_flags", "p1_shown")


def connect(autocommit: bool = True) -> psycopg.Connection:
    return psycopg.connect(get_p1_settings().database_url, autocommit=autocommit, row_factory=dict_row)


_local = threading.local()


@contextmanager
def cursor() -> Iterator[psycopg.Cursor]:
    """One autocommit connection per thread, reopened if it dropped (a fresh connection costs about 15 ms)."""
    conn = getattr(_local, "conn", None)
    if conn is None or conn.closed or conn.broken:
        conn = _local.conn = connect()
    with conn.cursor() as cur:
        yield cur


def _load_pg():
    """tech-1's loader, imported by path (kg/ is data plus scripts, not an installed package)."""
    spec = importlib.util.spec_from_file_location("kg_load_pg", ROOT / "kg" / "load_pg.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def migrate() -> None:
    with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
        for f in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(f.read_text(encoding="utf-8"))
        conn.execute(P1_SCHEMA)
        conn.commit()


def graph_loaded() -> bool:
    with cursor() as cur:
        cur.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes) AS x")
        return bool(cur.fetchone()["x"])


def load_graph(reset: bool = False) -> dict:
    """Fill the kg_* tables from the seed (tech-1's load_seed, one transaction)."""
    lp = _load_pg()
    with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
        counts = lp.load_seed(conn, SEED, reset=reset)
        conn.commit()
    return counts


def ensure_ready() -> dict:
    migrate()
    if not graph_loaded():
        return load_graph()
    return {}


def reset_p1_tables() -> None:
    with cursor() as cur:
        for t in P1_TABLES:
            cur.execute(f"TRUNCATE {t}")
