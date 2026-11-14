"""The lab's own small store: the model call log and the answer cache (SQLite), plus references (a JSON file).

References live in a separate file on purpose, so "reset everything" can keep them for comparing after a reset.
When stream 7's Postgres arrives, the log and cache move there; the interface stays.
"""

from __future__ import annotations

import json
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
    system TEXT NOT NULL,
    user TEXT NOT NULL,
    text TEXT NOT NULL,
    ok INTEGER NOT NULL,
    error TEXT,
    latency_ms INTEGER NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    cached INTEGER NOT NULL,
    fake INTEGER NOT NULL,
    attempts INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_cache (
    key TEXT PRIMARY KEY,
    model TEXT NOT NULL,
    text TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    role TEXT NOT NULL,
    text TEXT NOT NULL,
    meta TEXT NOT NULL DEFAULT '{}'
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "lab.sqlite3"
        self.refs_path = self.data_dir / "references.json"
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
                "SELECT COUNT(*) FROM llm_calls WHERE substr(created_at,1,10)=? AND cached=0 AND fake=0",
                (today,),
            ).fetchone()
        return int(n)

    def summary_today(self) -> dict[str, Any]:
        today = now_iso()[:10]
        with self._lock:
            row = self._db.execute(
                """SELECT COUNT(*) AS calls, COALESCE(SUM(cost_usd),0) AS cost_usd,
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

    def cache_put(self, key: str, model: str, text: str, input_tokens: int | None,
                  output_tokens: int | None, cost_usd: float | None) -> None:
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO llm_cache VALUES (?,?,?,?,?,?,?)",
                (key, model, text, input_tokens, output_tokens, cost_usd, now_iso()),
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

    # -- conversations: a test student's chat with the Professor, every turn kept -----------------
    def new_conversation(self) -> int:
        t = now_iso()
        with self._lock:
            cur = self._db.execute("INSERT INTO conversations (created_at, updated_at, state) VALUES (?,?,'{}')", (t, t))
            self._db.commit()
            return int(cur.lastrowid)

    def conversation(self, cid: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._db.execute("SELECT * FROM conversations WHERE id=?", (cid,)).fetchone()
            if row is None:
                return None
            turns = self._db.execute("SELECT * FROM turns WHERE conversation_id=? ORDER BY id", (cid,)).fetchall()
        return {"id": row["id"], "created_at": row["created_at"], "updated_at": row["updated_at"],
                "state": json.loads(row["state"]),
                "turns": [{"id": t["id"], "created_at": t["created_at"], "role": t["role"], "text": t["text"],
                           "meta": json.loads(t["meta"])} for t in turns]}

    def conversations(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                """SELECT c.id, c.created_at, c.updated_at, COUNT(t.id) AS turns,
                          (SELECT text FROM turns WHERE conversation_id=c.id AND role='student' ORDER BY id LIMIT 1) AS first
                   FROM conversations c LEFT JOIN turns t ON t.conversation_id=c.id
                   GROUP BY c.id ORDER BY c.updated_at DESC, c.id DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def add_turn(self, cid: int, role: str, text: str, meta: dict[str, Any] | None = None) -> int:
        t = now_iso()
        with self._lock:
            cur = self._db.execute("INSERT INTO turns (conversation_id, created_at, role, text, meta) VALUES (?,?,?,?,?)",
                                   (cid, t, role, text, json.dumps(meta or {}, ensure_ascii=False)))
            self._db.execute("UPDATE conversations SET updated_at=? WHERE id=?", (t, cid))
            self._db.commit()
            return int(cur.lastrowid)

    def set_state(self, cid: int, state: dict[str, Any]) -> None:
        with self._lock:
            self._db.execute("UPDATE conversations SET state=? WHERE id=?", (json.dumps(state, ensure_ascii=False), cid))
            self._db.commit()

    def wipe_conversations(self) -> int:
        with self._lock:
            (n,) = self._db.execute("SELECT COUNT(*) FROM conversations").fetchone()
            self._db.execute("DELETE FROM turns")
            self._db.execute("DELETE FROM conversations")
            self._db.commit()
        return int(n)

    # -- references: one saved result per test, nothing more ------------------------------------
    def _read_refs(self) -> dict[str, Any]:
        if not self.refs_path.exists():
            return {}
        return json.loads(self.refs_path.read_text(encoding="utf-8"))

    def _write_refs(self, refs: dict[str, Any]) -> None:
        tmp = self.refs_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(refs, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.refs_path)

    def list_references(self) -> dict[str, Any]:
        with self._lock:
            return self._read_refs()

    def get_reference(self, test_key: str) -> dict[str, Any] | None:
        with self._lock:
            return self._read_refs().get(test_key)

    def set_reference(self, test_key: str, kind: str, payload: dict[str, Any]) -> dict[str, Any]:
        entry = {"kind": kind, "set_at": now_iso(), "payload": payload}
        with self._lock:
            refs = self._read_refs()
            refs[test_key] = entry
            self._write_refs(refs)
        return entry

    def delete_reference(self, test_key: str) -> bool:
        with self._lock:
            refs = self._read_refs()
            found = refs.pop(test_key, None) is not None
            self._write_refs(refs)
        return found

    def clear_references(self) -> int:
        with self._lock:
            n = len(self._read_refs())
            self._write_refs({})
        return n

    def close(self) -> None:
        self._db.close()
