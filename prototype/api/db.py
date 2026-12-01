"""Postgres: tech-1's graph schema and seed (kb/migrations, kg/load_pg.py), plus prototype 1's own tables.

The graph is loaded with tech-1's own `load_seed`, unchanged. Our tables are prefixed p1_ so they never
collide with the graph's.
"""

from __future__ import annotations

import importlib.util
import os
import threading
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from prototype.api.config import ROOT, get_p1_settings

MIGRATIONS = ROOT / "kb" / "migrations"
GRAPHS = ("common", "cs", "me", "econ", "founder", "design")  # programme graphs depend on common


SEED = ROOT / "seed_data" / "kg"  # every graph as plain JSON, loaded in order (tech-1's kg-retrieval-plan step 2)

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
CREATE TABLE IF NOT EXISTS p1_onboarding (
  id text PRIMARY KEY,            -- the draft id the browser keeps, so a refresh resumes
  student_id text UNIQUE,         -- set when onboarding finishes (U0001, U0002 ...)
  facts jsonb NOT NULL DEFAULT '{}'::jsonb,   -- each answer with its source: you_said | assumed | default | tested
  check_state jsonb NOT NULL DEFAULT '{}'::jsonb,  -- the onboarding check: subjects, questions asked, answers
  reveal jsonb,                   -- what the reveal screen showed, kept so the student can see it again
  created_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz
);
CREATE TABLE IF NOT EXISTS p1_quant_mock (
  student_id text NOT NULL,
  form_id integer NOT NULL,
  started_at double precision NOT NULL,
  form_fingerprint text NOT NULL,
  actions jsonb NOT NULL DEFAULT '[]'::jsonb,
  PRIMARY KEY (student_id, form_id)
);
CREATE TABLE IF NOT EXISTS p1_gate_mock (
  student_id text NOT NULL,
  form_id integer NOT NULL,
  attempt_id uuid NOT NULL,
  started_at double precision NOT NULL,
  form_fingerprint text NOT NULL,
  responses jsonb NOT NULL DEFAULT '{}'::jsonb,
  submitted_at double precision,
  reason text,
  result jsonb,
  PRIMARY KEY (student_id, form_id)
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

P1_TABLES = ("p1_clock", "p1_explanations", "p1_turns", "p1_memory", "p1_flags", "p1_shown", "p1_onboarding", "p1_events",
             "p1_sessions", "p1_change_feedback", "p1_flag_events", "p1_outside", "p1_outside_checks",
             "p1_sim_batches", "p1_week_log", "p1_quant_mock", "p1_gate_mock")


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


def _load_pg(graph: str = "cs"):
    """tech-1's loader, imported by path (kg/ is data plus scripts, not an installed package). It reads FUNDA_GRAPH once,
    at import, so each graph gets a fresh import with the variable set."""
    os.environ["FUNDA_GRAPH"] = graph
    spec = importlib.util.spec_from_file_location(f"kg_load_pg_{graph}", ROOT / "kg" / "load_pg.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def migrate() -> None:
    with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
        for f in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(f.read_text(encoding="utf-8"))
        conn.execute(P1_SCHEMA)
        from prototype.api import admin_edit, behaviour, feedback, flags, livesim, outside, perf, progress, rag, retrieve  # lazy: they import db

        conn.execute(perf.SCHEMA)  # p1.1 V8: p1_request_perf
        if conn.execute("SELECT to_regclass('kg_notes')").fetchone()[0]:  # the graph seed may load later
            rag.sync_index(conn.cursor())  # p1.1: the notes' full-text index is built at startup, not on first use
        conn.execute(retrieve.SCHEMA)  # A3: S3's foreign-key indexes (IF NOT EXISTS), for tech-1 to lift
        for mod in (behaviour, feedback, flags, admin_edit, progress, livesim, outside):
            conn.execute(mod.SCHEMA)
        conn.commit()


def graph_loaded(graph: str | None = None) -> bool:
    with cursor() as cur:
        if graph is None:
            cur.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes) AS x")
        else:
            cur.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes WHERE graph = %s) AS x", (graph,))
        return bool(cur.fetchone()["x"])


def load_graphs(graphs: list[str]) -> dict:
    """Fill these graphs' kg_* rows from the seed (tech-1's load_seed, one transaction, load order kept). A reset drops
    the volume (`up.sh reset`), since common can't be emptied while a programme graph depends on it."""
    lp = _load_pg(graphs[0])
    with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
        return lp.load_seed(conn, SEED, only=graphs)


def ensure_ready() -> dict:
    """Load every graph that isn't in the database yet (common first). Returns {graph: {table: rows}}."""
    migrate()
    missing = [g for g in GRAPHS if not graph_loaded(g)]
    counts = load_graphs(missing) if missing else {}
    if len(missing) != len(GRAPHS):
        loader = _load_pg("cs")
        with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
            loader.apply_g3_quarantine(conn)
            # Fresh graphs receive the authored notes through load_seed.
            for graph in ("cs", "me", "econ"):
                if graph not in missing:
                    added_notes = loader.load_new_course_notes(conn, SEED, graph=graph)
                    if added_notes:
                        counts.setdefault(graph, {})["kg_notes"] = added_notes
            added_questions = loader.load_priority_bank_batch(conn, SEED)
            added_questions += loader.apply_pyq_review(conn, SEED)
            added_questions += loader.load_priority_bank_batch(conn, SEED, version=37)
            loader.apply_pyq_repairs(conn, SEED)
            loader.fill_verified_source_metadata(conn)
        if added_questions:
            cs_counts = counts.setdefault("cs", {})
            cs_counts["kg_questions"] = cs_counts.get("kg_questions", 0) + added_questions
    return counts


def reset_p1_tables() -> None:
    with cursor() as cur:
        for t in P1_TABLES:
            cur.execute(f"TRUNCATE {t}")
