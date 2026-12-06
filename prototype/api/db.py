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
from psycopg import sql
from psycopg.rows import dict_row

from prototype.api.config import ROOT, get_p1_settings

QGEN_MIGRATIONS = ROOT / "app" / "qgen" / "migrations"  # question_candidates and friends (tech-3's qgen)
MIGRATIONS = ROOT / "kb" / "migrations"  # tech-1's graph schema (4.1); stream 3's v1 tables are in experiments/kb-v1-ingest
GRAPHS = ("common", "cs", "me", "econ", "founder", "design", "upsc")  # load order: programme graphs sit on common


SEED = ROOT / "seed_data" / "kg"  # every graph as plain JSON (seed_data/kg/<graph>/<table>.json), in load order (tech-1's kg-retrieval-plan step 2)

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
CREATE TABLE IF NOT EXISTS p1_goal_mock (
  student_id text NOT NULL,
  goal text NOT NULL,
  attempt_id uuid NOT NULL,
  started_at double precision NOT NULL,
  fingerprint text NOT NULL,
  responses jsonb NOT NULL DEFAULT '{}'::jsonb,
  result jsonb,
  reason text,
  PRIMARY KEY (student_id, goal)
);
ALTER TABLE p1_goal_mock ADD COLUMN IF NOT EXISTS first_section_ended_at double precision;
CREATE TABLE IF NOT EXISTS p1_flags (
  id bigserial PRIMARY KEY,
  student_id text,
  question_id text NOT NULL,
  reason text NOT NULL,
  note text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS p1_challenge_days (
  student_id text NOT NULL,
  day integer NOT NULL,
  goal_id text NOT NULL,
  cards jsonb NOT NULL,
  results jsonb NOT NULL DEFAULT '{}'::jsonb,
  judgments jsonb NOT NULL DEFAULT '{}'::jsonb,
  stopped boolean NOT NULL DEFAULT false,
  PRIMARY KEY (student_id, day)
);
CREATE TABLE IF NOT EXISTS p1_challenge_ghosts (
  student_id text NOT NULL,
  day integer NOT NULL,
  run_id uuid NOT NULL,
  cards jsonb NOT NULL,
  card_set text[] NOT NULL,
  started_at timestamptz NOT NULL,
  best_seconds double precision,
  result jsonb,
  PRIMARY KEY (student_id, run_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_challenge_ghost_active
  ON p1_challenge_ghosts (student_id, day) WHERE result IS NULL;
CREATE INDEX IF NOT EXISTS p1_challenge_ghost_history ON p1_challenge_ghosts (student_id, day);
CREATE TABLE IF NOT EXISTS p1_arena_runs (
  id uuid PRIMARY KEY,
  student_id text NOT NULL,
  room text NOT NULL,
  kind text NOT NULL,               -- mock | paper | practice | talk | sprint | studio
  title text NOT NULL,
  state text NOT NULL,              -- counted | practice | live (a sprint still running)
  score integer,
  out_of integer,
  headline text NOT NULL DEFAULT '',
  axes jsonb NOT NULL DEFAULT '{}'::jsonb,   -- {axis: {level 0..4, note}}, set by the room's own recipe
  detail jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz
);
CREATE INDEX IF NOT EXISTS p1_arena_runs_student ON p1_arena_runs (student_id, finished_at);
CREATE TABLE IF NOT EXISTS p1_shares (token text PRIMARY KEY, student_id text NOT NULL, study_days integer NOT NULL CHECK (study_days >= 0), created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS p1_shares_student ON p1_shares (student_id);
CREATE TABLE IF NOT EXISTS p1_calendar_overrides (
  day date NOT NULL,
  cohort text NOT NULL DEFAULT 'all',
  kind text NOT NULL,
  label text NOT NULL,
  follows_weekday text,
  PRIMARY KEY (day, cohort, kind)
);
ALTER TABLE p1_calendar_overrides ADD COLUMN IF NOT EXISTS load text NOT NULL DEFAULT 'medium';
CREATE TABLE IF NOT EXISTS p1_calendar_settings (
  student_id text PRIMARY KEY,
  anchor_date date NOT NULL,
  cohort text,
  study_holidays boolean NOT NULL DEFAULT false
);
ALTER TABLE p1_calendar_settings ADD COLUMN IF NOT EXISTS exam_schedule_known boolean NOT NULL DEFAULT false;
ALTER TABLE p1_calendar_settings ADD COLUMN IF NOT EXISTS exam_schedule_period text;
CREATE TABLE IF NOT EXISTS p1_calendar_exams (
  student_id text NOT NULL,
  id text NOT NULL,
  exam_date date NOT NULL,
  course_id text NOT NULL,
  PRIMARY KEY (student_id, id)
);
CREATE TABLE IF NOT EXISTS p1_calendar_slots (
  student_id text NOT NULL,
  id text NOT NULL,
  kind text NOT NULL CHECK (kind IN ('class', 'free')),
  weekday integer NOT NULL CHECK (weekday BETWEEN 0 AND 6),
  start_minute integer NOT NULL CHECK (start_minute BETWEEN 0 AND 1439),
  end_minute integer NOT NULL CHECK (end_minute BETWEEN 1 AND 1440 AND end_minute > start_minute),
  course_id text,
  PRIMARY KEY (student_id, id)
);
"""

COURSE_SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_unmapped_topics (
  topic_id     text PRIMARY KEY,
  graph        text NOT NULL,
  course_id    text NOT NULL,
  mapping_state text NOT NULL DEFAULT 'unmapped' CHECK (mapping_state = 'unmapped'),
  reason       text NOT NULL,
  review_state text NOT NULL DEFAULT 'pending' CHECK (review_state IN ('pending', 'reviewed')),
  change_id    bigint NOT NULL REFERENCES p1_course_changes(id),
  updated_at   timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE p1_unmapped_topics ADD COLUMN IF NOT EXISTS mapping_state text NOT NULL DEFAULT 'unmapped'
  CHECK (mapping_state = 'unmapped');
CREATE TABLE IF NOT EXISTS p1_course_availability (
  course_id   text PRIMARY KEY,
  graph       text NOT NULL,
  available   boolean NOT NULL,
  snapshot    jsonb NOT NULL,
  change_id   bigint REFERENCES p1_course_changes(id),
  updated_at  timestamptz NOT NULL DEFAULT now()
);
"""

P1_TABLES = ("p1_clock", "p1_explanations", "p1_turns", "p1_memory", "p1_flags", "p1_shown", "p1_onboarding", "p1_events",
             "p1_sessions", "p1_change_feedback", "p1_flag_events", "p1_outside", "p1_outside_checks", "p1_outside_diagnostic",
             "p1_sim_batches", "p1_week_log", "p1_quant_mock", "p1_gate_mock",  # 2.5 live sim, codex outside + mocks
             "p1_outside_vivas", "p1_goal_mock", "p1_shares",
             "p1_threads", "p1_session_notes", "p1_jobs",  # Part 2: threads, session notes, background jobs
             "p1_notebook_versions", "p1_notebook_mixes", "p1_notebook_agent_off",  # T167: the student's notebook and version history
             "p1_memory_log", "p1_memory_tombstones", "p1_instructions", "p1_vectors",  # memory version 2
             "p1_proposals", "p1_plan_meta", "p1_nudges", "p1_tool_calls",  # Part 4
             "p1_spoken", "p1_voice_pending",  # Part 5
             "p1_degraded",  # 6.4 audit leaks: silent fallbacks, counted
             "p1_feed", "p1_request_perf", "p1_sim_scenarios",  # T153: live feed, request timings, time machine
             "p1_rapid_fire", "p1_rapid_fire_done",  # T153: engine2's rapid-fire check (made on first use)
             "p1_reward_purchases", "p1_pack_opens", "p1_challenge_days", "p1_challenge_ghosts", "p1_arena_runs",
             "p1_you_settings", "p1_you_disputes",  # the You page: the student's own settings and disputes
             "p1_todos", "p1_todo_visits", "p1_studio_projects", "p1_notebook_upload_consents", "p1_calendar_overrides", "p1_calendar_settings", "p1_calendar_exams", "p1_calendar_slots", "p1_calendar_busy")
# T153 (DECISIONS Reset-1): the rest of the reset. Every p1_/p2_ table sits in exactly one of these groups or in
# P1_TABLES; tests/test_reset_all.py fails on a new table nobody placed.
# The change log and both tables that reference it must be truncated together.
ADMIN_TABLES = ("p1_admin_edits", "p1_retired_questions", "p1_edit_queue",
                "p1_course_changes", "p1_unmapped_topics", "p1_course_availability")
P1_KEPT = {"p1_course_changes": "emptied by reset.py, after its sets are undone in kg_*",
           "p1_note_fts": "word index over kg_notes, re-synced by course_changes.refresh_readers",
           "p1_todo_sources": "T171 release source catalogue, independent of student activity"}
P2_TABLES = ("p2_attempt_events", "p2_trigger_log", "p2_review_shadow", "p2_shadow_verdicts", "p2_evidence_factors",
             "p2_answer_log", "p2_topic_state", "p2_unit_state", "p2_course_grade", "p2_student",
             "p2_item_param", "p2_item_seed", "p2_item_version", "p2_fsrs_params", "p2_config")  # config refills lazily
OTHER_TABLES = ("question_seen", "retrieval_events")  # per-student bank history; Plux retrieval log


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
        from prototype.api import course_changes  # 6.5: the course-data change log (kept on lab reset)
        conn.execute(course_changes.SCHEMA)
        conn.execute(COURSE_SCHEMA)
        from prototype.api import degraded, rewards

        conn.execute(degraded.SCHEMA)
        conn.execute(rewards.SCHEMA)
        from prototype.api import riff_pages

        conn.execute(riff_pages.SCHEMA)
        for mod in (behaviour, feedback, flags, admin_edit, progress, livesim, outside):  # C2, B3, C1; 2.5 live sim; codex outside checks
            conn.execute(mod.SCHEMA)
        from prototype.api import outside_work

        conn.execute(outside_work.SCHEMA)
        from prototype.api import context, jobs, threads  # Part 2 (context registers the job handlers)

        conn.execute(threads.SCHEMA)
        conn.execute(jobs.SCHEMA)
        from prototype.api import calendar_busy, notebook  # T167; a student's own busy days

        conn.execute(notebook.SCHEMA)
        conn.execute(calendar_busy.SCHEMA)
        from prototype.api import memory_store, vectors  # memory version 2 (Part 3, memory-architecture-v2)

        conn.execute(memory_store.SCHEMA)
        from prototype.api import nudges, planlog, proposals, tools  # Part 4

        for mod in (proposals, planlog, nudges, tools):
            conn.execute(mod.SCHEMA)
        from prototype.api import todos

        conn.execute(todos.SCHEMA)
        todos.seed(conn)
        from prototype.api.speech import spoken  # Part 5
        from prototype.api.voice import pending

        conn.execute(spoken.SCHEMA)
        conn.execute(pending.SCHEMA)
        from prototype.api import core_loop_runtime  # the live learning engine's cl_* tables

        core_loop_runtime.migrate(conn)
        vectors.migrate(conn)  # pgvector; a database without it means vectors are off, nothing else changes
        for f in sorted(QGEN_MIGRATIONS.glob("*.sql")):  # 6.4: the question bank lives in the same database
            conn.execute(f.read_text(encoding="utf-8"))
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


# Set once ensure_ready() has finished. Background threads started at import (the Board's warm-up) wait on it: run
# beside the migration and seed load, they deadlocked on its table locks and could build the world from a half-loaded DB.
READY = threading.Event()


def ensure_ready() -> dict:
    """Load missing graphs and activate the packaged bank in the same transaction."""
    counts = _ensure_ready()
    READY.set()
    return counts


def _ensure_ready() -> dict:
    migrate()
    loader = _load_pg("cs")
    import release

    bank_version, _ = release.latest()
    with psycopg.connect(get_p1_settings().database_url, autocommit=False) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda:bank-startup'))")
        loaded = {g for g, in conn.execute("SELECT DISTINCT graph FROM kg_nodes")}
        missing = [g for g in GRAPHS if g not in loaded]
        # A partial v51 load cannot mark the whole bank active before the upgrade.
        counts = loader.load_seed(
            conn, SEED, only=missing, commit=False, record_release=not loaded or bank_version != 51
        ) if missing else {}
        if len(missing) != len(GRAPHS):
            conn.execute("SELECT set_config('funda.api_edit', 'on', true)")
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
            loader.apply_t123_pyq_repairs(conn, SEED)
            loader.fill_verified_source_metadata(conn)
            loader.remove_held_generated_items(conn)
            loader.activate_bank_v39(conn, SEED)
            loader.activate_quant_bank(conn, SEED)
            if added_questions:
                cs_counts = counts.setdefault("cs", {})
                cs_counts["kg_questions"] = cs_counts.get("kg_questions", 0) + added_questions
            for graph, added in loader.activate_bank_v51(conn, SEED).items():
                graph_counts = counts.setdefault(graph, {})
                graph_counts["kg_questions"] = graph_counts.get("kg_questions", 0) + added
    return counts


def truncate(tables, schema: str = "public", restart: bool = False) -> list[str]:
    """Empty these tables in one statement; a table not made yet (made on first use) is skipped. No CASCADE: a table
    that points at one of these and is not in the list makes it fail loudly instead of emptying silently."""
    with cursor() as cur:
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s AND tablename = ANY(%s)", (schema, list(tables)))
        present = {r["tablename"] for r in cur.fetchall()}
        have = [t for t in tables if t in present]
        if have:
            names = sql.SQL(", ").join(sql.Identifier(schema, t) for t in have)
            cur.execute(sql.SQL("TRUNCATE {}" + (" RESTART IDENTITY" if restart else "")).format(names))
    return have


def reset_p1_tables() -> None:
    from prototype.api import degraded

    degraded.reset_memory()  # the counts not yet written go with the table
    truncate(P1_TABLES)


def reset_uploads() -> int:
    """Live uploads (kb.ingest) are admin changes too: their notes, upload rows, model cache and documents go, as
    kg/load_pg.py _clear_uploads does on a full reload. No seed node has origin 'upload'. Returns notes deleted."""
    with connect(autocommit=False) as conn:
        if not conn.execute("SELECT to_regclass('kg_uploads') IS NOT NULL AS ok").fetchone()["ok"]:
            return 0
        n = conn.execute("DELETE FROM kg_nodes WHERE origin = 'upload'").rowcount  # edges, parts, vectors by cascade
        conn.execute("DELETE FROM kg_uploads")
        conn.execute("DELETE FROM kg_llm_cache")
        conn.execute("""DELETE FROM documents d WHERE d.bucket = 'admin_upload'
                        AND NOT EXISTS (SELECT 1 FROM kg_notes WHERE document_id = d.id)
                        AND NOT EXISTS (SELECT 1 FROM kg_question_sources WHERE document_id = d.id)
                        AND NOT EXISTS (SELECT 1 FROM kg_resources WHERE document_id = d.id)""")
        conn.commit()
    return n
