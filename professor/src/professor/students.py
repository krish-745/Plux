"""Student data in Postgres (professor/migrations/001_students.sql): profiles, finished courses, evidence, placement
and prove-it sessions with their attempts, plan history and conversations. Test students only.

One connection, autocommit, behind a lock (the lab serves one person at a time). Every method returns plain dicts.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .config import PACKAGE_ROOT

MIGRATIONS = PACKAGE_ROOT / 'migrations'
TABLES = ('student_memories', 'student_turns', 'student_conversations', 'student_plans', 'student_attempts', 'student_evidence',
          'student_sessions', 'student_courses_done', 'student_profiles')


def _iso(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {k: (v.isoformat() if hasattr(v, 'isoformat') else v) for k, v in row.items()}


class Students:
    def __init__(self, database_url: str, migrations: Path = MIGRATIONS):
        self.database_url = database_url
        self.migrations = migrations
        self._conn: psycopg.Connection | None = None
        self._lock = threading.RLock()

    def _db(self) -> psycopg.Connection:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg.connect(self.database_url, autocommit=True, connect_timeout=5, row_factory=dict_row)
        return self._conn

    def _all(self, sql: str, params: Any = ()) -> list[dict[str, Any]]:
        with self._lock:
            try:
                cur = self._db().execute(sql, params)
                return [_iso(r) for r in cur.fetchall()] if cur.description else []
            except psycopg.OperationalError:
                self._conn = None
                raise

    def _one(self, sql: str, params: Any = ()) -> dict[str, Any] | None:
        rows = self._all(sql, params)
        return rows[0] if rows else None

    def migrate(self) -> list[str]:
        done = []
        for f in sorted(self.migrations.glob('*.sql')):
            with self._lock:
                self._db().execute(f.read_text(encoding='utf-8'))
            done.append(f.name)
        return done

    # -- profiles --------------------------------------------------------------------------------------------------
    def create_profile(self) -> dict[str, Any]:
        with self._lock:
            n = self._one("SELECT coalesce(max(substring(id from 5)::int), 0) + 1 AS n FROM student_profiles "
                          "WHERE id ~ '^lab-[0-9]+$'")['n']
            return self._one('INSERT INTO student_profiles (id, label) VALUES (%s, %s) RETURNING *',
                             (f'lab-{n}', f'lab student {n}'))

    def profile(self, sid: str) -> dict[str, Any] | None:
        return self._one('SELECT * FROM student_profiles WHERE id = %s', (sid,))

    def update_profile(self, sid: str, **fields: Any) -> dict[str, Any]:
        allowed = {'programme', 'semesters_done', 'goal_id', 'minutes_per_session'}
        sets = {k: v for k, v in fields.items() if k in allowed}
        if not sets:
            return self.profile(sid)
        cols = ', '.join(f'{k} = %s' for k in sets)
        return self._one(f'UPDATE student_profiles SET {cols}, updated_at = now() WHERE id = %s RETURNING *',
                         (*sets.values(), sid))

    def profiles(self) -> list[dict[str, Any]]:
        return self._all(
            """SELECT p.*, (SELECT count(*) FROM student_evidence e WHERE e.student_id = p.id) AS evidence,
                      (SELECT count(*) FROM student_plans l WHERE l.student_id = p.id) AS plans,
                      (SELECT count(*) FROM student_courses_done c WHERE c.student_id = p.id) AS courses_done
               FROM student_profiles p ORDER BY p.updated_at DESC, p.id DESC""")

    # -- courses done ----------------------------------------------------------------------------------------------
    def set_courses_done(self, sid: str, course_ids: list[str], source: str) -> int:
        with self._lock:
            self._db().execute('DELETE FROM student_courses_done WHERE student_id = %s AND source = %s', (sid, source))
            for c in course_ids:
                self._db().execute('INSERT INTO student_courses_done VALUES (%s, %s, %s) ON CONFLICT DO NOTHING',
                                   (sid, c, source))
        return len(course_ids)

    def courses_done(self, sid: str) -> list[str]:
        return [r['course_id'] for r in self._all(
            'SELECT course_id FROM student_courses_done WHERE student_id = %s ORDER BY course_id', (sid,))]

    # -- evidence --------------------------------------------------------------------------------------------------
    def add_evidence(self, sid: str, rows: list[dict[str, Any]]) -> int:
        with self._lock:
            for r in rows:
                self._db().execute(
                    'INSERT INTO student_evidence (student_id, skill_id, item_id, kind, passed, strength, unseen, alone,'
                    ' source, session_id) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)',
                    (sid, r['skill_id'], r.get('item_id'), r['kind'], r['passed'], r['strength'],
                     r.get('unseen', False), r.get('alone', False), r['source'], r.get('session_id')))
        return len(rows)

    def evidence(self, sid: str) -> list[dict[str, Any]]:
        return self._all('SELECT * FROM student_evidence WHERE student_id = %s ORDER BY at, id', (sid,))

    # -- sessions and attempts ---------------------------------------------------------------------------------------
    def open_session(self, sid: str, kind: str, topic_ids: list[str], result: dict | None = None) -> dict[str, Any]:
        return self._one('INSERT INTO student_sessions (student_id, kind, topic_ids, result) VALUES (%s, %s, %s, %s) '
                         'RETURNING *', (sid, kind, topic_ids, Jsonb(result or {})))

    def session(self, session_id: int) -> dict[str, Any] | None:
        return self._one('SELECT * FROM student_sessions WHERE id = %s', (session_id,))

    def update_session(self, session_id: int, *, status: str | None = None, result: dict | None = None) -> dict:
        s = self.session(session_id)
        return self._one(
            "UPDATE student_sessions SET status = %s, result = %s, "
            "finished_at = CASE WHEN %s IN ('done', 'stopped') THEN now() ELSE finished_at END WHERE id = %s RETURNING *",
            (status or s['status'], Jsonb(result if result is not None else s['result']), status or s['status'],
             session_id))

    def sessions(self, sid: str) -> list[dict[str, Any]]:
        return self._all('SELECT * FROM student_sessions WHERE student_id = %s ORDER BY id', (sid,))

    def ask_question(self, session_id: int, sid: str, question_id: str, topic_id: str) -> dict[str, Any]:
        return self._one('INSERT INTO student_attempts (session_id, student_id, question_id, topic_id) '
                         'VALUES (%s, %s, %s, %s) RETURNING *', (session_id, sid, question_id, topic_id))

    def record_answer(self, attempt_id: int, answer: str, correct: bool | None, checked_by: str | None,
                      detail: dict[str, Any]) -> dict[str, Any]:
        return self._one('UPDATE student_attempts SET answer_text = %s, correct = %s, checked_by = %s, '
                         'check_detail = %s, answered_at = now() WHERE id = %s RETURNING *',
                         (answer, correct, checked_by, Jsonb(detail), attempt_id))

    def attempts(self, *, session_id: int | None = None, sid: str | None = None) -> list[dict[str, Any]]:
        if session_id is not None:
            return self._all('SELECT * FROM student_attempts WHERE session_id = %s ORDER BY id', (session_id,))
        return self._all('SELECT * FROM student_attempts WHERE student_id = %s ORDER BY id', (sid,))

    def seen_questions(self, sid: str) -> set[str]:
        return {r['question_id'] for r in self._all(
            'SELECT DISTINCT question_id FROM student_attempts WHERE student_id = %s', (sid,))}

    # -- plans -----------------------------------------------------------------------------------------------------
    def save_plan(self, sid: str, goal_id: str, readiness: float, steps: list[dict], graph_loaded_at: str) -> dict:
        return self._one('INSERT INTO student_plans (student_id, goal_id, readiness, steps, graph_loaded_at) '
                         'VALUES (%s, %s, %s, %s, %s) RETURNING *',
                         (sid, goal_id, readiness, Jsonb(steps), graph_loaded_at))

    def plans(self, sid: str) -> list[dict[str, Any]]:
        return self._all('SELECT * FROM student_plans WHERE student_id = %s ORDER BY id', (sid,))

    # -- conversations ---------------------------------------------------------------------------------------------
    def new_conversation(self, sid: str) -> int:
        return int(self._one('INSERT INTO student_conversations (student_id) VALUES (%s) RETURNING id', (sid,))['id'])

    def conversation(self, cid: int) -> dict[str, Any] | None:
        c = self._one('SELECT * FROM student_conversations WHERE id = %s', (cid,))
        if c is None:
            return None
        c['turns'] = self._all('SELECT id, role, text, meta, created_at FROM student_turns WHERE conversation_id = %s '
                               'ORDER BY id', (cid,))
        return c

    def conversations(self, limit: int = 30) -> list[dict[str, Any]]:
        return self._all(
            """SELECT c.id, c.student_id, c.created_at, c.updated_at,
                      (SELECT count(*) FROM student_turns t WHERE t.conversation_id = c.id) AS turns,
                      (SELECT text FROM student_turns t WHERE t.conversation_id = c.id AND role = 'student'
                       ORDER BY id LIMIT 1) AS first
               FROM student_conversations c ORDER BY c.updated_at DESC, c.id DESC LIMIT %s""", (limit,))

    def add_turn(self, cid: int, role: str, text: str, meta: dict[str, Any] | None = None) -> int:
        with self._lock:
            row = self._one('INSERT INTO student_turns (conversation_id, role, text, meta) VALUES (%s, %s, %s, %s) '
                            'RETURNING id', (cid, role, text, Jsonb(json.loads(json.dumps(meta or {}, default=str)))))
            self._db().execute('UPDATE student_conversations SET updated_at = now() WHERE id = %s', (cid,))
        return int(row['id'])

    def set_state(self, cid: int, state: dict[str, Any]) -> None:
        with self._lock:
            self._db().execute('UPDATE student_conversations SET state = %s WHERE id = %s', (Jsonb(state), cid))

    # -- memory (Claude-style: index of one-liners every turn, bodies on demand) -----------------------------------
    def memories(self, sid: str) -> list[dict[str, Any]]:
        return self._all('SELECT * FROM student_memories WHERE student_id = %s ORDER BY type, name', (sid,))

    def memory(self, mid: int) -> dict[str, Any] | None:
        return self._one('SELECT * FROM student_memories WHERE id = %s', (mid,))

    def save_memory(self, sid: str, type_: str, name: str, description: str, body: str, source: str,
                    turn_id: int | None = None) -> tuple[dict[str, Any], bool]:
        """Insert, or update the memory with the same name (never a duplicate). Returns (row, created)."""
        before = self._one('SELECT id FROM student_memories WHERE student_id = %s AND name = %s', (sid, name))
        row = self._one(
            'INSERT INTO student_memories (student_id, type, name, description, body, source, source_turn_id) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (student_id, name) DO UPDATE SET type = EXCLUDED.type, '
            'description = EXCLUDED.description, body = EXCLUDED.body, source = EXCLUDED.source, '
            'source_turn_id = EXCLUDED.source_turn_id, updated_at = now() RETURNING *',
            (sid, type_, name, description, body, source, turn_id))
        return row, before is None

    def update_memory(self, mid: int, **fields: Any) -> dict[str, Any] | None:
        sets = {k: v for k, v in fields.items() if k in ('type', 'description', 'body') and v is not None}
        if not sets:
            return self.memory(mid)
        cols = ', '.join(f'{k} = %s' for k in sets)
        return self._one(f"UPDATE student_memories SET {cols}, source = 'student', updated_at = now() "
                         'WHERE id = %s RETURNING *', (*sets.values(), mid))

    def delete_memory(self, mid: int) -> bool:
        return self._one('DELETE FROM student_memories WHERE id = %s RETURNING id', (mid,)) is not None

    def set_summary(self, cid: int, summary: str, upto: int) -> None:
        with self._lock:
            self._db().execute('UPDATE student_conversations SET summary = %s, summary_upto = %s WHERE id = %s',
                               (summary, upto, cid))

    # -- reset -----------------------------------------------------------------------------------------------------
    def wipe(self) -> int:
        """Lab reset: every student_* row. The kg_* graph is never touched."""
        with self._lock:
            n = self._one('SELECT count(*) AS n FROM student_profiles')['n']
            self._db().execute('TRUNCATE ' + ', '.join(TABLES) + ' RESTART IDENTITY')
        return int(n)
