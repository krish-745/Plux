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
        self._db.commit()

    # -- call log ------------------------------------------------------------------------------
    def log_call(self, row: dict[str, Any]) -> int:
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        with self._lock:
            cur = self._db.execute(f"INSERT INTO llm_calls ({cols}) VALUES ({marks})", list(row.values()))
            self._db.commit()
            return int(cur.lastrowid)

    def recent_calls(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute("SELECT * FROM llm_calls ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def real_calls_today(self) -> int:
        """Calls that reached a provider today (UTC): not cached, not fake. Counts toward the daily cap."""
        today = now_iso()[:10]
        with self._lock:
            (n,) = self._db.execute(
                "SELECT COUNT(*) FROM llm_calls WHERE substr(created_at,1,10)=? AND cached=0 AND fake=0 AND attempts>0",
                (today,),
            ).fetchone()
        return int(n)

    def summary_today(self) -> dict[str, Any]:
        today = now_iso()[:10]
        with self._lock:
            row = self._db.execute(
                """SELECT COUNT(*) AS calls, COALESCE(SUM(cost_usd),0) AS cost_usd,
                          COALESCE(SUM(cached),0) AS cache_hits,
                          COALESCE(SUM(reasoning_tokens),0) AS reasoning_tokens,
                          COALESCE(AVG(CASE WHEN cached=0 AND ok=1 THEN latency_ms END),0) AS avg_latency_ms,
                          COALESCE(SUM(CASE WHEN ok=0 THEN 1 ELSE 0 END),0) AS failures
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
                  cost_usd: float | None, thinking: str | None = None, reasoning_tokens: int | None = None) -> None:
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO llm_cache (key, model, text, thinking, input_tokens, output_tokens, "
                "reasoning_tokens, cost_usd, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (key, model, text, thinking, input_tokens, output_tokens, reasoning_tokens, cost_usd, now_iso()),
            )
            self._db.commit()

    # -- reset ---------------------------------------------------------------------------------
    def wipe_calls(self) -> int:
        with self._lock:
            (n,) = self._db.execute("SELECT COUNT(*) FROM llm_calls").fetchone()
            self._db.execute("DELETE FROM llm_calls")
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
