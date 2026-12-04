"""One database (6.4 unified backend): a small sqlite3-shaped connection over Postgres.

The engine's Store (experiments/prototype_1_3/event_store.py, tech-2's, unchanged) and the model door's call log
(modeldoor/store.py) were written against sqlite3 and kept their data in files under P1_DATA_DIR (engine.sqlite,
llm.sqlite3), where Adminer, a reset and a turn's transaction could not see them. This shim lets that code run on
the same Postgres database as everything else, each in its own schema (`engine`, `llm`), without rewriting it:

- `?` placeholders become `%s` (a literal `%` is escaped only when there are parameters, as psycopg expects);
- `INSERT OR REPLACE INTO t` becomes an upsert on t's key (CONFLICT_KEYS);
- `json_extract(col, '$.a')` becomes `jsonb_extract_path(col::jsonb, 'a')`, so numbers come back as numbers;
- `sqlite_master` lookups read information_schema for the shim's schema;
- `cursor.lastrowid` comes from `RETURNING id` on tables that have an id column;
- `PRAGMA user_version` (read, or `= n`) lives in a one-row table `user_version_pragma`, 0 until set.

Rows are fetched eagerly. A read that is not inside a write transaction ends its transaction at once, so an idle
thread never holds a lock that a reset's DROP TABLE would wait on. Writes stay open until commit(), as in sqlite3.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Iterable

import psycopg

CONFLICT_KEYS = {
    "student_skill_state": ("student_id", "skill_id"),
    "llm_token_ratio": ("model",),
    "llm_cache": ("key",),
}
ID_TABLES = {"admin_log", "llm_calls", "llm_fallbacks"}

_JSON = re.compile(r"json_extract\(\s*([A-Za-z_][A-Za-z0-9_.]*)\s*,\s*'\$\.([A-Za-z0-9_.]+)'\s*\)")
_REPLACE = re.compile(r"^\s*INSERT\s+OR\s+REPLACE\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)\s*(\(([^)]*)\))?", re.I | re.S)
_INSERT = re.compile(r"^\s*INSERT\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)", re.I)
_WRITE = re.compile(r"^\s*(INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|TRUNCATE)\b", re.I)


_MULTI = re.compile(r"^(INSERT INTO \S+(?: \([^)]*\))? VALUES )\(([^()]*)\)( ON CONFLICT .*)?$", re.S)

class Row(tuple):
    """A tuple that also answers row["col"] and dict(row), like sqlite3.Row."""

    _cols: tuple[str, ...] = ()

    def __new__(cls, values: Iterable[Any], cols: tuple[str, ...]):
        r = super().__new__(cls, values)
        r._cols = cols
        return r

    def __getitem__(self, k):  # type: ignore[override]
        if isinstance(k, str):
            return tuple.__getitem__(self, self._cols.index(k))
        return tuple.__getitem__(self, k)

    def keys(self) -> list[str]:
        return list(self._cols)


class Cursor:
    def __init__(self, rows: list[Row], rowcount: int, lastrowid: int | None) -> None:
        self._rows = rows
        self._i = 0
        self.rowcount = rowcount
        self.lastrowid = lastrowid

    def fetchone(self):
        if self._i >= len(self._rows):
            return None
        self._i += 1
        return self._rows[self._i - 1]

    def fetchall(self) -> list[Row]:
        out, self._i = self._rows[self._i:], len(self._rows)
        return out

    def __iter__(self):
        return iter(self.fetchall())


_PRAGMA_UV = re.compile(r"\s*PRAGMA\s+user_version\s*(?:=\s*(\d+))?\s*;?\s*$", re.I)


def translate(sql: str, has_params: bool, schema: str) -> tuple[str, bool]:
    """sqlite SQL -> Postgres SQL; returns (sql, wants_id)."""
    if "sqlite_master" in sql:
        return (f"SELECT table_name AS name FROM information_schema.tables WHERE table_schema = '{schema}'", False)
    s = _JSON.sub(lambda m: f"jsonb_extract_path({m.group(1)}::jsonb, '" + "', '".join(m.group(2).split(".")) + "')",
                  sql)
    m = _REPLACE.match(s)
    if m:
        table = m.group(1)
        keys = CONFLICT_KEYS[table]
        cols = [c.strip() for c in m.group(3).split(",")] if m.group(3) else None
        s = re.sub(r"^\s*INSERT\s+OR\s+REPLACE\s+INTO", "INSERT INTO", s, count=1, flags=re.I)
        if cols is None:
            s += f" ON CONFLICT ({', '.join(keys)}) DO UPDATE SET " + _all_but(table, keys)
        else:
            rest = [c for c in cols if c not in keys]
            s += f" ON CONFLICT ({', '.join(keys)}) DO " + (
                "UPDATE SET " + ", ".join(f"{c} = EXCLUDED.{c}" for c in rest) if rest else "NOTHING")
    if schema == "llm":  # llm_calls has a column named user, a reserved word in Postgres
        s = re.sub(r'(?<!["\w.])user(?!["\w])', '"user"', s)
    if has_params:
        s = s.replace("%", "%%")
    s = s.replace("?", "%s")
    ins = _INSERT.match(s)
    wants_id = bool(ins and ins.group(1) in ID_TABLES and "RETURNING" not in s.upper())
    if wants_id:
        s += " RETURNING id"
    return s, wants_id


_VALUE_COLS = {"student_skill_state": ("state_json",)}


def _all_but(table: str, keys: tuple[str, ...]) -> str:
    return ", ".join(f"{c} = EXCLUDED.{c}" for c in _VALUE_COLS[table])


class PgConn:
    """sqlite3.Connection-shaped, over one psycopg connection per thread, with search_path set to `schema`."""

    def __init__(self, dsn: str, schema: str, ddl: str | None = None) -> None:
        self.dsn = dsn
        self.schema = schema
        self._local = threading.local()
        with psycopg.connect(dsn, autocommit=True) as c:
            c.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
            if ddl:
                c.execute(f"SET search_path TO {schema}")
                c.execute(ddl)

    def _conn(self) -> psycopg.Connection:
        c = getattr(self._local, "c", None)
        if c is None or c.closed:
            c = psycopg.connect(self.dsn, options=f"-c search_path={self.schema} -c funda.api_edit=on")
            self._local.c = c
            self._local.dirty = False
        return c

    def _user_version(self, set_to: int | None) -> Cursor:
        """sqlite's `PRAGMA user_version`: the engine marks a one-off rebuild (the D019 proof states) with it."""
        c = self._conn()
        if set_to is None:
            with c.cursor() as cur:
                cur.execute("SELECT to_regclass('user_version_pragma') IS NOT NULL")
                have = cur.fetchone()[0]
                v = 0
                if have:
                    cur.execute("SELECT v FROM user_version_pragma WHERE id = 1")
                    r = cur.fetchone()
                    v = int(r[0]) if r else 0
            if not self._local.dirty:
                c.rollback()
            return Cursor([Row((v,), ("user_version",))], 1, None)
        with c.cursor() as cur:
            cur.execute("CREATE TABLE IF NOT EXISTS user_version_pragma (id INTEGER PRIMARY KEY, v INTEGER NOT NULL)")
            cur.execute("INSERT INTO user_version_pragma (id, v) VALUES (1, %s) "
                        "ON CONFLICT (id) DO UPDATE SET v = EXCLUDED.v", (set_to,))
        self._local.dirty = True
        return Cursor([], 1, None)

    def execute(self, sql: str, params: Iterable[Any] | None = None) -> Cursor:
        m = _PRAGMA_UV.match(sql)
        if m:
            return self._user_version(int(m.group(1)) if m.group(1) else None)
        c = self._conn()
        has = params is not None
        q, wants_id = translate(sql, has, self.schema)
        write = bool(_WRITE.match(q))
        with c.cursor() as cur:
            cur.execute(q, tuple(params) if has else None)
            rows: list[Row] = []
            last = None
            if cur.description:
                cols = tuple(d.name for d in cur.description)
                rows = [Row(r, cols) for r in cur.fetchall()]
                if wants_id and rows:
                    last = int(rows[0][0])
                    rows = []
            n = cur.rowcount
        if write:
            self._local.dirty = True
        elif not self._local.dirty:
            c.rollback()  # a plain read: end its transaction so no lock stays open between requests
        return Cursor(rows, n, last)

    def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> Cursor:
        c = self._conn()
        q, _ = translate(sql, True, self.schema)
        rows = [tuple(p) for p in seq]
        m = _MULTI.match(q)
        if m and len(rows) > 1:  # one statement per chunk of rows: far fewer round trips than row by row (T111)
            head, ph, tail = m.group(1), m.group(2), m.group(3) or ""
            n = 0
            try:
                with c.transaction(), c.cursor() as cur:  # savepoint: a duplicate key inside one chunk falls back below
                    for i in range(0, len(rows), 500):
                        chunk = rows[i:i + 500]
                        cur.execute(head + ", ".join(f"({ph})" for _ in chunk) + tail, [v for r in chunk for v in r])
                        n += cur.rowcount
                self._local.dirty = True
                return Cursor([], n, None)
            except psycopg.Error:
                pass
        with c.cursor() as cur:
            cur.executemany(q, rows)
            n = cur.rowcount
        self._local.dirty = True
        return Cursor([], n, None)

    def executescript(self, script: str) -> None:
        c = self._conn()
        c.execute(script)
        self._local.dirty = True

    def commit(self) -> None:
        self._conn().commit()
        self._local.dirty = False

    def rollback(self) -> None:
        self._conn().rollback()
        self._local.dirty = False

    def close(self) -> None:
        c = getattr(self._local, "c", None)
        if c is not None and not c.closed:
            c.close()
