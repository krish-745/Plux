"""The model door's small store: the call log and the answer cache (SQLite in P1_DATA_DIR).

Ported from 6.1-integration `professor/src/professor/store.py` (call log and cache only; the lab's references are
not needed here). Added for the prototype: the effort, the model's thinking and its reasoning-token count, kept in
both the log and the cache so a cached answer shows the same thinking.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    call_type TEXT NOT NULL,
    model TEXT NOT NULL,
    effort TEXT,
    system TEXT NOT NULL,
    user TEXT NOT NULL,
    text TEXT NOT NULL,
    thinking TEXT,
    ok INTEGER NOT NULL,
    error TEXT,
    latency_ms INTEGER NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    reasoning_tokens INTEGER,
    cost_usd REAL,
    cached INTEGER NOT NULL,
    fake INTEGER NOT NULL,
    attempts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_fallbacks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    call_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    request_id TEXT,
    route TEXT,
    student_id TEXT,
    session_id TEXT
);
CREATE TABLE IF NOT EXISTS llm_cache (
    key TEXT PRIMARY KEY,
    model TEXT NOT NULL,
    text TEXT NOT NULL,
    thinking TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    reasoning_tokens INTEGER,
    cost_usd REAL,
    created_at TEXT NOT NULL
);
"""


# Columns added after the first release of llm_calls. Added to an existing file on open (ALTER TABLE ADD COLUMN, all
# nullable), so a SQLite file written before them keeps working and keeps its rows.
ADDED_COLUMNS = {
    "request_id": "TEXT",   # which API request made the call (X-Request-Id)
    "route": "TEXT",        # that request's route template, e.g. /api/students/{sid}/today
    "student_id": "TEXT",   # the student in the path or body, when there is one
    "session_id": "TEXT",   # the practice or chat session, when the request carries one
    "model_note": "TEXT",   # why the door used LLM_MODEL instead of LLM_MODEL_BY_CALL's pick, when it did
    # Part 2 §2.8: what the conversation layer sent, and what the provider cached
    "sections": "TEXT",          # JSON: estimated tokens per context section (S0..V)
    "cache_read_tokens": "INTEGER",
    "thread_id": "TEXT",
    "turn_id": "TEXT",
    "est_tokens": "INTEGER",     # the assembler's estimate, to correct the token ratio from
    "error_kind": "TEXT",        # context_window | rate_limit | timeout | cap | other
}
CACHE_ADDED_COLUMNS = {"student_id": "TEXT"}  # so Forget can delete one student's cached replies (Part 3 §3.6)

RATIO_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_token_ratio (
    model TEXT PRIMARY KEY,
    ratio REAL NOT NULL,     -- reported prompt tokens / estimated, as a moving average
    n INTEGER NOT NULL,
    updated_at TEXT NOT NULL
);
"""
RATIO_ALPHA = 0.2
RATIO_BOUNDS = (0.4, 3.0)


def _embed_types() -> tuple[str, ...]:
    """The embedding call types, from the registry's kind (kb_query and kb_rows are embeddings without the prefix)."""
    from . import registry

    return tuple(sorted(n for n, c in registry.CALLS.items() if c.kind == "embed"))


def _in(names: tuple[str, ...]) -> str:
    return "(" + ", ".join("?" for _ in names) + ")"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "llm.sqlite3"
        self._lock = threading.Lock()
        self._db = sqlite3.connect(self.db_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)
        have = {r["name"] for r in self._db.execute("PRAGMA table_info(llm_calls)")}
        for col, kind in ADDED_COLUMNS.items():
            if col not in have:
                self._db.execute(f"ALTER TABLE llm_calls ADD COLUMN {col} {kind}")
        have = {r["name"] for r in self._db.execute("PRAGMA table_info(llm_cache)")}
        for col, kind in CACHE_ADDED_COLUMNS.items():
            if col not in have:
                self._db.execute(f"ALTER TABLE llm_cache ADD COLUMN {col} {kind}")
        self._db.executescript(RATIO_SCHEMA)
        self._db.commit()

    # -- token ratio (Part 2 §2.5) ------------------------------------------------------------
    def update_ratio(self, model: str, observed: float) -> None:
        lo, hi = RATIO_BOUNDS
        observed = min(max(observed, lo), hi)
        with self._lock:
            row = self._db.execute("SELECT ratio, n FROM llm_token_ratio WHERE model=?", (model,)).fetchone()
            ratio = observed if row is None else (1 - RATIO_ALPHA) * row["ratio"] + RATIO_ALPHA * observed
            n = 1 if row is None else row["n"] + 1
            self._db.execute("INSERT OR REPLACE INTO llm_token_ratio (model, ratio, n, updated_at) VALUES (?,?,?,?)",
                             (model, ratio, n, now_iso()))
            self._db.commit()

    def token_ratio(self, model: str) -> float:
        with self._lock:
            row = self._db.execute("SELECT ratio FROM llm_token_ratio WHERE model=?", (model,)).fetchone()
        return float(row["ratio"]) if row else 1.0

    # -- call log ------------------------------------------------------------------------------
    def log_call(self, row: dict[str, Any]) -> int:
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        with self._lock:
            cur = self._db.execute(f"INSERT INTO llm_calls ({cols}) VALUES ({marks})", list(row.values()))
            self._db.commit()
            return int(cur.lastrowid)

    def log_fallback(self, row: dict[str, Any]) -> None:
        """A template reply used because the model's failed or was rejected. Kept, so a restart doesn't lose it."""
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        with self._lock:
            self._db.execute(f"INSERT INTO llm_fallbacks ({cols}) VALUES ({marks})", list(row.values()))
            self._db.commit()

    def report_rows(self) -> list[dict[str, Any]]:
        """Every call without the prompt and reply text (they are large): what the cost view aggregates."""
        with self._lock:
            rows = self._db.execute(
                "SELECT id, created_at, call_type, model, effort, ok, error, latency_ms, input_tokens, output_tokens, "
                "reasoning_tokens, cost_usd, cached, fake, attempts, request_id, route, student_id, session_id, "
                "model_note, sections, cache_read_tokens, thread_id, error_kind FROM llm_calls ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def fallback_rows(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM llm_fallbacks ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def recent_calls(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM llm_calls ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def real_calls_today(self, student_id: str | None = None) -> int:
        """Calls that reached a provider today (UTC): not cached, not fake. Counts toward the daily cap; with a
        student id, that student's calls only (LLM_STUDENT_DAILY_CAP)."""
        today = now_iso()[:10]
        emb = _embed_types()  # embeddings have their own cap (memory-architecture-v2 §3); by kind, so kb_* too (T156)
        q = ("SELECT COUNT(*) FROM llm_calls WHERE substr(created_at,1,10)=? AND cached=0 AND fake=0 AND attempts>0 "
             f"AND call_type NOT IN {_in(emb)}")
        args: list[Any] = [today, *emb]
        if student_id:
            q += " AND student_id=?"
            args.append(student_id)
        with self._lock:
            (n,) = self._db.execute(q, args).fetchone()
        return int(n)

    def embed_calls_today(self) -> int:
        today = now_iso()[:10]
        emb = _embed_types()
        with self._lock:
            (n,) = self._db.execute("SELECT COUNT(*) FROM llm_calls WHERE substr(created_at,1,10)=? AND fake=0 "
                                    f"AND attempts>0 AND call_type IN {_in(emb)}", (today, *emb)).fetchone()
        return int(n)

    def students_today(self, limit: int = 5) -> list[dict[str, Any]]:
        """T156: the students with the most real calls today, counted as LLM_STUDENT_DAILY_CAP counts them (the same
        filters as real_calls_today with a student id). Off-the-record calls keep no student, so they never show."""
        today = now_iso()[:10]
        emb = _embed_types()
        with self._lock:
            rows = self._db.execute(
                "SELECT student_id, COUNT(*) AS calls FROM llm_calls WHERE substr(created_at,1,10)=? AND cached=0 "
                f"AND fake=0 AND attempts>0 AND call_type NOT IN {_in(emb)} AND student_id IS NOT NULL "
                "GROUP BY student_id ORDER BY COUNT(*) DESC, student_id LIMIT ?", (today, *emb, limit)).fetchall()
        return [{"student_id": r["student_id"], "calls": int(r["calls"])} for r in rows]

    def spend_today(self) -> dict[str, float]:
        """T156: today's dollars by call kind. A cache hit and a fake call log 0.0; an unpriced call logs NULL (counted
        in summary_today's unpriced_calls and in degraded `cost`), so this is a floor when any call is unpriced."""
        today = now_iso()[:10]
        emb = _embed_types()
        with self._lock:
            row = self._db.execute(
                f"SELECT COALESCE(SUM(CASE WHEN call_type IN {_in(emb)} THEN 0 ELSE cost_usd END),0) AS chat, "
                f"COALESCE(SUM(CASE WHEN call_type IN {_in(emb)} THEN cost_usd ELSE 0 END),0) AS embed "
                "FROM llm_calls WHERE substr(created_at,1,10)=?", (*emb, *emb, today)).fetchone()
        return {"chat": float(row["chat"]), "embed": float(row["embed"])}

    def forget_student(self, student_id: str) -> dict[str, int]:
        """Part 3 §3.6 step 6: blank the content of the student's logged calls (the cost numbers stay) and delete
        their cached replies."""
        with self._lock:
            a = self._db.execute("UPDATE llm_calls SET system='', user='', text='', thinking=NULL "
                                 "WHERE student_id=? AND created_at <= ?", (student_id, now_iso())).rowcount
            b = self._db.execute("DELETE FROM llm_cache WHERE student_id=?", (student_id,)).rowcount
            self._db.commit()
        return {"calls_blanked": a, "cache_deleted": b}

    def summary_today(self) -> dict[str, Any]:
        today = now_iso()[:10]
        with self._lock:
            row = self._db.execute(
                """SELECT COUNT(*) AS calls, COALESCE(SUM(cost_usd),0) AS cost_usd,
                          COALESCE(SUM(cached),0) AS cache_hits,
                          COALESCE(SUM(reasoning_tokens),0) AS reasoning_tokens,
                          COALESCE(AVG(CASE WHEN cached=0 AND ok=1 THEN latency_ms END),0) AS avg_latency_ms,
                          COALESCE(SUM(CASE WHEN ok=0 THEN 1 ELSE 0 END),0) AS failures,
                          COALESCE(SUM(CASE WHEN cost_usd IS NULL AND ok=1 AND cached=0 AND fake=0 THEN 1 ELSE 0 END),0)
                              AS unpriced_calls
                   FROM llm_calls WHERE substr(created_at,1,10)=?""",
                (today,),
            ).fetchone()
        return dict(row)

    # -- cache ---------------------------------------------------------------------------------
    def cache_get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM llm_cache WHERE key=?", (key,)).fetchone()
        return dict(row) if row else None

    def cache_put(self, key: str, model: str, text: str, input_tokens: int | None, output_tokens: int | None,
                  cost_usd: float | None, thinking: str | None = None, reasoning_tokens: int | None = None,
                  student_id: str | None = None) -> None:
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO llm_cache (key, model, text, thinking, input_tokens, output_tokens, "
                "reasoning_tokens, cost_usd, created_at, student_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (key, model, text, thinking, input_tokens, output_tokens, reasoning_tokens, cost_usd, now_iso(),
                 student_id),
            )
            self._db.commit()

    # -- reset ---------------------------------------------------------------------------------
    def wipe_calls(self) -> int:
        with self._lock:
            (n,) = self._db.execute("SELECT COUNT(*) FROM llm_calls").fetchone()
            self._db.execute("DELETE FROM llm_calls")
            self._db.execute("DELETE FROM llm_fallbacks")
            self._db.commit()
        return int(n)

    def wipe_cache(self) -> int:
        with self._lock:
            (n,) = self._db.execute("SELECT COUNT(*) FROM llm_cache").fetchone()
            self._db.execute("DELETE FROM llm_cache")
            self._db.commit()
        return int(n)

    def close(self) -> None:
        with self._lock:
            self._db.close()


# --- 6.4 unified backend: the same log and cache in Postgres (schema `llm` of the one database) ----------------------
# Same columns as the SQLite SCHEMA plus every ADDED_COLUMNS entry, so the methods above run unchanged through
# prototype/api/pgshim.py. created_at stays ISO text: the daily cap compares its first 10 characters.
PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_calls (
    id bigserial PRIMARY KEY, created_at text NOT NULL, call_type text NOT NULL, model text NOT NULL, effort text,
    system text NOT NULL, "user" text NOT NULL, text text NOT NULL, thinking text, ok int NOT NULL, error text,
    latency_ms int NOT NULL, input_tokens int, output_tokens int, reasoning_tokens int, cost_usd double precision,
    cached int NOT NULL, fake int NOT NULL, attempts int NOT NULL,
    request_id text, route text, student_id text, session_id text, model_note text, sections text,
    cache_read_tokens int, thread_id text, turn_id text, est_tokens int, error_kind text
);
CREATE INDEX IF NOT EXISTS llm_calls_day ON llm_calls (substr(created_at, 1, 10));
CREATE TABLE IF NOT EXISTS llm_fallbacks (
    id bigserial PRIMARY KEY, created_at text NOT NULL, call_type text NOT NULL, reason text NOT NULL,
    request_id text, route text, student_id text, session_id text
);
CREATE TABLE IF NOT EXISTS llm_cache (
    key text PRIMARY KEY, model text NOT NULL, text text NOT NULL, thinking text, input_tokens int,
    output_tokens int, reasoning_tokens int, cost_usd double precision, created_at text NOT NULL, student_id text
);
CREATE TABLE IF NOT EXISTS llm_token_ratio (
    model text PRIMARY KEY, ratio double precision NOT NULL, n int NOT NULL, updated_at text NOT NULL
);
"""


class PgStore(Store):
    """The model door's store in Postgres. Same methods; `data_dir` is accepted and unused."""

    def __init__(self, data_dir: Path | None = None, dsn: str | None = None) -> None:
        from prototype.api.config import get_p1_settings
        from prototype.api.pgshim import PgConn

        self.data_dir = Path(data_dir) if data_dir else None
        self.db_path = None
        self._lock = threading.Lock()
        self._db = PgConn(dsn or get_p1_settings().database_url, "llm", PG_SCHEMA)


def make_store(data_dir: Path) -> Store:
    """Postgres by default (one database); LLM_STORE=sqlite keeps the old file in P1_DATA_DIR."""
    import os

    return Store(data_dir) if os.environ.get("LLM_STORE", "").lower() == "sqlite" else PgStore(data_dir)
