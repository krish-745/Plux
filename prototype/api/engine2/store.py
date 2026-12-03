"""Postgres reads and writes for prototype 2. The only module that talks to the database.

Reads stream 4's graph (kg_* tables and views, kg/SCHEMA.md); writes the p2_* tables (schema.sql). Postgres only:
DATABASE_URL must be a postgresql:// URL (experiments/prototype_2/pg_setup.sh prints one).
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from functools import wraps
from pathlib import Path

import psycopg

from prototype.api.engine2 import units
from prototype.api.engine2.config import Config
from prototype.api.engine2.evidence import Factors
from prototype.api.engine2.mastery import SkillState
from prototype.api.engine2.memory import DEFAULT_WEIGHTS, MemoryState
from prototype.api.engine2.prior import CourseGrade

SCHEMA = Path(__file__).with_name("schema.sql")


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        raise RuntimeError("prototype 2 runs on Postgres only: set DATABASE_URL (experiments/prototype_2/pg_setup.sh)")
    return url


def connect(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or database_url())


def migrate(conn: psycopg.Connection) -> None:
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda.engine2.migration:' || current_schema()))")
        conn.execute(SCHEMA.read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ versions

class MissingActiveVersion(LookupError):
    """No active version is available to a reader that cannot initialize it."""


def active_config(conn: psycopg.Connection, *, initialize: bool = True) -> tuple[int, Config]:
    """The active config; the defaults are inserted as version 1 the first time."""
    row = conn.execute('SELECT version, "values" FROM p2_config WHERE active').fetchone()
    if row is None:
        if not initialize:
            raise MissingActiveVersion("p2_config")
        conn.execute('INSERT INTO p2_config (active, note, "values") VALUES (true, %s, %s) '
                     'ON CONFLICT (active) WHERE active DO NOTHING', ("defaults", json.dumps(Config().to_json())))
        row = conn.execute('SELECT version, "values" FROM p2_config WHERE active').fetchone()
    return row[0], Config.from_json(row[1])


def active_fsrs(conn: psycopg.Connection, *, initialize: bool = True) -> tuple[int, tuple[float, ...]]:
    """The active FSRS-6 weights; the stock defaults (engine/fsrs.py) are inserted the first time."""
    row = conn.execute("SELECT version, weights FROM p2_fsrs_params WHERE active").fetchone()
    if row is None:
        if not initialize:
            raise MissingActiveVersion("p2_fsrs_params")
        conn.execute("INSERT INTO p2_fsrs_params (active, weights, meta) VALUES (true, %s, %s) "
                     "ON CONFLICT (active) WHERE active DO NOTHING",
                     (list(DEFAULT_WEIGHTS), json.dumps({"source": "FSRS-6 stock defaults"})))
        row = conn.execute("SELECT version, weights FROM p2_fsrs_params WHERE active").fetchone()
    return row[0], tuple(row[1])


def adopt_fsrs(conn: psycopg.Connection, weights: list[float], meta: dict) -> int:
    """Make a new weight set the active one, in one transaction."""
    with conn.transaction():
        conn.execute("UPDATE p2_fsrs_params SET active = false WHERE active")
        return conn.execute("INSERT INTO p2_fsrs_params (active, weights, meta) VALUES (true, %s, %s) "
                            "RETURNING version", (weights, json.dumps(meta))).fetchone()[0]


def adopt_items(conn: psycopg.Connection, rows: list[tuple[str, float, float, int]], meta: dict) -> int:
    """Make a new set of question difficulties the active one, in one transaction. rows: (question, b, var, n)."""
    with conn.transaction():
        conn.execute("UPDATE p2_item_version SET active = false WHERE active")
        v = conn.execute("INSERT INTO p2_item_version (active, meta) VALUES (true, %s) RETURNING version",
                         (json.dumps(meta),)).fetchone()[0]
        with conn.cursor().copy("COPY p2_item_param (version, question_id, b, var, n_answers) FROM STDIN") as cp:
            for q, b, var, n in rows:
                cp.write_row((v, q, b, var, n))
    return v


# ------------------------------------------------------------------------------------------------ questions

def seed_items(conn: psycopg.Connection, cfg: Config) -> int:
    """Write down a starting difficulty for every question not seen before, from stream 4's 1 to 10 rank. Once written
    it never changes: the rank is relative and shifts when questions are added, so only real answers move it after."""
    return conn.execute("""INSERT INTO p2_item_seed (question_id, rank, prior_b)
                           SELECT q.id, q.difficulty, COALESCE(((to_jsonb(q)->>'raw_difficulty')::double precision - 10) / 2,
                                                              (q.difficulty - %s) / %s, 0)
                           FROM kg_questions q JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'
                           ON CONFLICT (question_id) DO NOTHING""", (cfg.diff_mid, cfg.diff_scale)).rowcount


def item_seeds(conn: psycopg.Connection) -> dict[str, float]:
    return dict(conn.execute("SELECT question_id, prior_b FROM p2_item_seed").fetchall())


def item_seeds_one(conn: psycopg.Connection, question_id: str) -> float:
    return conn.execute("SELECT prior_b FROM p2_item_seed WHERE question_id = %s", (question_id,)).fetchone()[0]


def active_items(conn: psycopg.Connection, *, initialize: bool = True) -> int:
    """The active question-difficulty version. Version 1 is empty: every question at its seed."""
    row = conn.execute("SELECT version FROM p2_item_version WHERE active").fetchone()
    if row is None:
        if not initialize:
            raise MissingActiveVersion("p2_item_version")
        conn.execute("INSERT INTO p2_item_version (active, meta) VALUES (true, %s) "
                     "ON CONFLICT (active) WHERE active DO NOTHING",
                     (json.dumps({"source": "seeds only", "through_log_id": 0}),))
        row = conn.execute("SELECT version FROM p2_item_version WHERE active").fetchone()
    return row[0]


def item_version(conn: psycopg.Connection, version: int) -> tuple[dict[str, tuple[float, float, int]], dict]:
    """({question: (b, var, n_answers)}, meta) for one version."""
    rows = conn.execute("SELECT question_id, b, var, n_answers FROM p2_item_param WHERE version = %s",
                        (version,)).fetchall()
    meta = conn.execute("SELECT meta FROM p2_item_version WHERE version = %s", (version,)).fetchone()[0]
    return {q: (b, var, n) for q, b, var, n in rows}, meta


def calibration_rows(conn: psycopg.Connection, after_id: int) -> list[tuple]:
    """Answers that count (single questions, weight > 0) logged after `after_id`, in log order:
    (id, event_id, question, y, weight, a, c, theta_before, var_before, recall_before, config_version)."""
    return conn.execute("""SELECT id, event_id, question_id, y, weight, a, c, theta_before, var_before, recall_before,
                                  config_version
                           FROM p2_answer_log WHERE kind = 'answer' AND weight > 0 AND question_id IS NOT NULL
                             AND id > %s ORDER BY id""", (after_id,)).fetchall()


# ------------------------------------------------------------------------------------------------ the graph

def _memo(fn):
    """Cache a one-argument KG lookup on the instance, so the cache goes away with it."""
    @wraps(fn)
    def wrapper(self, key):
        k = (fn.__name__, key)
        if k not in self._memo:
            self._memo[k] = fn(self, key)
        return self._memo[k]
    return wrapper


_SHARED: dict = {}


def _shared_for(conn: psycopg.Connection) -> dict:
    """The process-wide cache for the graph this connection sees. The key changes when any graph table gains,
    loses or rewrites a row (row count plus the newest writing transaction), so an edit starts a fresh cache."""
    parts = [conn.execute("SELECT current_schemas(false)::text").fetchone()[0]]
    for table in ("kg_nodes", "kg_edges", "kg_skills", "kg_questions", "kg_answers"):
        n, newest = conn.execute(f"SELECT count(*), max(xmin::text::bigint) FROM {table}").fetchone()
        parts.append((table, n, newest))
    key = tuple(map(str, parts))
    shared = _SHARED.get(key)
    if shared is None:
        _SHARED.clear()
        shared = _SHARED[key] = {"memo": {}}
    return shared


class KG:
    """Read-only view of stream 4's graph, cached per instance. Skills are always canonical ids."""

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn
        # What the graph tables say does not change between engines, and rebuilding it cost ~0.7 s per shadow job
        # (units, courses). One cache per process, dropped whenever the graph tables are written.
        self._shared = _shared_for(conn)
        self._canon: dict[str, str] | None = self._shared.get("canon")
        self._courses: dict[str, frozenset[str]] | None = self._shared.get("courses")
        self._memo: dict = self._shared["memo"]
        self._units: dict[str, units.Unit] | None = self._shared.get("units")
        self._singletons: dict[str, units.Unit] | None = self._shared.get("singletons")

    def _q(self, sql: str, args: tuple = ()) -> list[tuple]:
        return self.conn.execute(sql, args).fetchall()

    def canonical(self, skill_id: str) -> str:
        if self._canon is None:
            self._canon = self._shared["canon"] = dict(self._q("SELECT skill, canonical FROM kg_skill_canonical"))
        if skill_id not in self._canon:
            raise KeyError(f"unknown skill {skill_id!r}")
        return self._canon[skill_id]

    def units(self, grouped: bool = True) -> dict[str, units.Unit]:
        if self._units is None:
            skills = self._q("""WITH home_topics AS MATERIALIZED (
                                    SELECT e.src, topic.id, topic.name FROM kg_edges e
                                    JOIN kg_topics topic ON topic.id = e.dst
                                    JOIN kg_skills s ON s.id = e.src
                                    JOIN kg_node_courses c ON c.node_id = topic.id
                                      AND c.course_id = COALESCE(to_jsonb(s)->>'course_id', c.course_id)
                                    WHERE e.type = 'part_of'
                                )
                                SELECT DISTINCT ON (s.id) s.id, COALESCE(t.id, s.id),
                                       COALESCE(t.name, s.name), s.name
                                FROM kg_skills s JOIN kg_skill_canonical k ON k.skill = s.id AND k.canonical = s.id
                                LEFT JOIN home_topics t ON t.src = s.id ORDER BY s.id, t.id""")
            from prototype.api.grading import parse_key

            candidates = self._q("""SELECT DISTINCT k.canonical, q.id, q.format, a.answer, a.options FROM kg_edges e
                                   JOIN kg_skill_canonical k ON k.skill = e.dst
                                   JOIN kg_questions q ON q.id = e.src AND q.kind = 'question'
                                   JOIN kg_answers a ON a.question_id = q.id AND a.answer <> ''
                                   WHERE e.type = 'tests' AND COALESCE(e.w, 1) > 0
                                     AND q.format IN ('mcq', 'msq', 'numeric')""")
            questions = [(skill, item) for skill, item, fmt, key, options in candidates
                         if parse_key(fmt, key, options).gradable]
            self._units = units.build(skills, questions)
            self._singletons = units.build([(skill, skill, name, name) for skill, _, _, name in skills], questions)
            self._shared["units"], self._shared["singletons"] = self._units, self._singletons
        return self._units if grouped else self._singletons

    @_memo
    def question(self, question_id: str) -> tuple[float | None, str | None, int | None]:
        """(difficulty 1 to 10, format, number of MCQ options)."""
        rows = self._q("""SELECT q.difficulty, q.format, cardinality(a.options)
                          FROM kg_questions q JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'
                          LEFT JOIN kg_answers a ON a.question_id = q.id WHERE q.id = %s""", (question_id,))
        if not rows:
            raise KeyError(f"unknown question {question_id!r}")
        return rows[0]

    @_memo
    def source(self, question_id: str) -> str:
        source, trust = self._q("""SELECT source, to_jsonb(q)->>'trust' FROM kg_questions q WHERE id = %s""",
                                (question_id,))[0]
        if trust in {"machine-checked", "person-checked", "calibrated"}:
            return "bank"
        return "generated" if source == "derived" else "proposed"

    @_memo
    def raw_difficulty(self, question_id: str) -> int | None:
        return self._q("SELECT (to_jsonb(q)->>'raw_difficulty')::int FROM kg_questions q WHERE id = %s",
                       (question_id,))[0][0]

    @_memo
    def tags(self, question_id: str) -> dict[str, float]:
        """The question's skills, as canonical ids, with their tests weights (duplicates of one skill add up)."""
        out: dict[str, float] = {}
        for skill, w in self._q("""SELECT k.canonical, e.w FROM kg_edges e JOIN kg_skill_canonical k ON k.skill = e.dst
                                   WHERE e.type = 'tests' AND e.src = %s ORDER BY e.dst""", (question_id,)):
            out[skill] = out.get(skill, 0.0) + float(w if w is not None else 1.0)
        return out

    @_memo
    def skill_questions(self, skill_id: str) -> tuple[str, ...]:
        """Every question (not stem) that tests the skill or any duplicate of it."""
        return tuple(r[0] for r in self._q("""SELECT DISTINCT e.src FROM kg_edges e
                                              JOIN kg_skill_canonical k ON k.skill = e.dst
                                              JOIN kg_nodes n ON n.id = e.src AND n.kind = 'question'
                                              WHERE e.type = 'tests' AND k.canonical = %s ORDER BY 1""", (skill_id,)))

    @_memo
    def course_questions(self, skill_id: str) -> tuple[str, ...]:
        """Every question on the skills defined by the same course as this skill."""
        return tuple(r[0] for r in self._q("""SELECT DISTINCT e.src FROM kg_node_courses s
                                              JOIN kg_node_courses t ON t.course_id = s.course_id
                                              JOIN kg_edges e ON e.dst = t.node_id AND e.type = 'tests'
                                              JOIN kg_nodes n ON n.id = e.src AND n.kind = 'question'
                                              WHERE s.node_id = %s ORDER BY 1""", (skill_id,)))

    def courses(self, skill_id: str) -> frozenset[str]:
        """Every course that teaches the skill or a duplicate of it (walks part_of up). kg_node_courses is a
        recursive view that costs the same for one skill as for all, so every skill is read in one query."""
        if self._courses is None:
            by: dict[str, set[str]] = {}
            for skill, course in self._q("""SELECT DISTINCT k.canonical, c.course_id FROM kg_skill_canonical k
                                            JOIN kg_node_courses c ON c.node_id = k.skill"""):
                by.setdefault(skill, set()).add(course)
            self._courses = self._shared["courses"] = {k: frozenset(v) for k, v in by.items()}
        return self._courses.get(skill_id, frozenset())

    @_memo
    def prereqs(self, skill_id: str) -> tuple[str, ...]:
        """The skill's prerequisites as canonical leaf skills: a `requires` edge to a topic means all its skills."""
        rows = self._q("""WITH RECURSIVE r(id) AS (
                              SELECT e.dst FROM kg_edges e JOIN kg_skill_canonical k ON k.skill = e.src
                              WHERE e.type = 'requires' AND k.canonical = %s
                              UNION
                              SELECT c.src FROM kg_edges c JOIN r ON c.dst = r.id WHERE c.type = 'part_of')
                          SELECT DISTINCT k.canonical FROM r JOIN kg_skill_canonical k ON k.skill = r.id
                          WHERE k.canonical <> %s ORDER BY 1""", (skill_id, skill_id))
        return tuple(r[0] for r in rows)


# ------------------------------------------------------------------------------------------------ students

def ensure_student(conn: psycopg.Connection, student_id: str) -> None:
    conn.execute("INSERT INTO p2_student (student_id) VALUES (%s) ON CONFLICT DO NOTHING", (student_id,))


def lock_student(conn: psycopg.Connection, student_id: str) -> None:
    conn.execute("SELECT student_id FROM p2_student WHERE student_id = %s FOR UPDATE", (student_id,))


def set_grades(conn: psycopg.Connection, student_id: str, grades: list[CourseGrade]) -> None:
    ensure_student(conn, student_id)
    for g in grades:
        conn.execute("""INSERT INTO p2_course_grade (student_id, course_id, grade, completed_at) VALUES (%s, %s, %s, %s)
                        ON CONFLICT (student_id, course_id) DO UPDATE SET grade = EXCLUDED.grade,
                        completed_at = EXCLUDED.completed_at""", (student_id, g.course_id, g.grade, g.completed_at))


def grades(conn: psycopg.Connection, student_id: str) -> list[CourseGrade]:
    return [CourseGrade(c, float(g), at) for c, g, at in conn.execute(
        "SELECT course_id, grade, completed_at FROM p2_course_grade WHERE student_id = %s ORDER BY course_id",
        (student_id,)).fetchall()]


def student_scale(conn: psycopg.Connection, student_id: str) -> float:
    row = conn.execute("SELECT fsrs_scale FROM p2_student WHERE student_id = %s", (student_id,)).fetchone()
    return float(row[0]) if row else 1.0


def set_student_scale(conn: psycopg.Connection, student_id: str, scale: float) -> None:
    conn.execute("UPDATE p2_student SET fsrs_scale = %s WHERE student_id = %s", (scale, student_id))


# ------------------------------------------------------------------------------------------------ state

STATE_COLS = ("student_id, skill_id, theta, var, b_ref, fsrs_s, fsrs_d, last_review_at, passed_items, last_was_miss, "
              "n_answers, status, due_at, prior_source, updated_at")


def _state(row: tuple) -> SkillState:
    (sid, skill, theta, var, b_ref, s, d, last, passed, miss, n, status, due, src, upd) = row
    mem = MemoryState(s, d, last) if s is not None else None
    return SkillState(sid, skill, theta, var, b_ref, mem, tuple(passed), miss, n, status, due, src, upd)


def load_states(conn: psycopg.Connection, student_id: str, skills: list[str] | None = None,
                lock: bool = False, *, unit: bool = False) -> dict[str, SkillState]:
    table, key = ("p2_unit_state", "unit_id") if unit else ("p2_topic_state", "skill_id")
    cols = STATE_COLS.replace("skill_id", key)
    sql = f"SELECT {cols} FROM {table} WHERE student_id = %s"
    args: tuple = (student_id,)
    if skills is not None:
        sql += f" AND {key} = ANY(%s)"
        args += (list(skills),)
    sql += f" ORDER BY {key}" + (" FOR UPDATE" if lock else "")
    return {r[1]: _state(r) for r in conn.execute(sql, args).fetchall()}


def save_state(conn: psycopg.Connection, s: SkillState, engine_version: str, config_version: int,
               *, unit: bool = False) -> None:
    table, key = ("p2_unit_state", "unit_id") if unit else ("p2_topic_state", "skill_id")
    cols = STATE_COLS.replace("skill_id", key)
    m = s.memory
    conn.execute(
        f"""INSERT INTO {table} ({cols}, engine_version, config_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (student_id, {key}) DO UPDATE SET theta = EXCLUDED.theta, var = EXCLUDED.var,
              b_ref = EXCLUDED.b_ref, fsrs_s = EXCLUDED.fsrs_s, fsrs_d = EXCLUDED.fsrs_d,
              last_review_at = EXCLUDED.last_review_at, passed_items = EXCLUDED.passed_items,
              last_was_miss = EXCLUDED.last_was_miss, n_answers = EXCLUDED.n_answers, status = EXCLUDED.status,
              due_at = EXCLUDED.due_at, prior_source = EXCLUDED.prior_source, updated_at = EXCLUDED.updated_at,
              engine_version = EXCLUDED.engine_version, config_version = EXCLUDED.config_version""",
        (s.student_id, s.skill_id, s.theta, s.var, s.b_ref, m.s if m else None, m.d if m else None,
         m.last_review_at if m else None, list(s.passed_items), s.last_was_miss, s.n_answers, s.status, s.due_at,
         s.prior_source, s.updated_at, engine_version, config_version))


LOG_COLS = ("event_id, student_id, at, kind, question_id, skill_id, event, y, weight, note, a, b, c, p_before, "
            "theta_before, var_before, recall_before, theta_after, var_after, fsrs_review, fsrs_grade, fsrs_s_after, "
            "fsrs_d_after, status_before, status_after, due_before, due_after, config_version, fsrs_version, "
            "fsrs_scale, item_version")


def append_log(conn: psycopg.Connection, row: dict) -> int:
    cols = [c.strip() for c in LOG_COLS.split(",")]
    vals = [json.dumps(row[c]) if c == "event" else row[c] for c in cols]
    return conn.execute(f"INSERT INTO p2_answer_log ({LOG_COLS}) VALUES ({', '.join(['%s'] * len(cols))}) RETURNING id",
                        vals).fetchone()[0]


def save_factors(conn: psycopg.Connection, evidence_id: int, f: Factors, weight: float) -> None:
    conn.execute(
        """INSERT INTO p2_evidence_factors (evidence_id, w_source, w_mode, hints, f_time, f_conf, t_skill, w)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (evidence_id, f.w_source, f.w_mode, f.hints, f.f_time, f.f_conf, f.t_skill, weight),
    )


def event_logged(conn: psycopg.Connection, event_id: str) -> bool:
    return conn.execute("SELECT EXISTS (SELECT 1 FROM p2_answer_log WHERE event_id = %s)", (event_id,)).fetchone()[0]


def has_answered(conn, student_id: str, question: str) -> bool:
    return conn.execute(
        """SELECT EXISTS (SELECT 1 FROM p2_answer_log WHERE student_id = %s AND question_id = %s
                          AND (event->>'attempt')::int = 1)""", (student_id, question),
    ).fetchone()[0]


def log_events(conn: psycopg.Connection, student_id: str) -> list[tuple[dict, int, int, float, int]]:
    """The student's events once each, in the order they were applied, with the config, FSRS weights, student scale
    and question difficulties they ran with: (raw event, config_version, fsrs_version, fsrs_scale, item_version)."""
    return conn.execute("""SELECT event, config_version, fsrs_version, fsrs_scale, item_version FROM p2_answer_log
                           WHERE id IN (SELECT min(id) FROM p2_answer_log WHERE student_id = %s GROUP BY event_id)
                           ORDER BY id""", (student_id,)).fetchall()


def unit_evidence(conn, student: str) -> dict[str, list[tuple]]:
    records = conn.execute(
        """SELECT u.obs->>'skill_id', e.question_id, e.event->>'mode', e.at, (u.obs->>'passed')::bool
           FROM p2_answer_log e
           CROSS JOIN LATERAL jsonb_array_elements(e.event->'unit_inputs') item(input)
           CROSS JOIN LATERAL (SELECT item.input->'observation' AS obs) u
           WHERE e.id IN (SELECT min(id) FROM p2_answer_log WHERE student_id = %s GROUP BY event_id)
             AND (u.obs->>'w')::double precision > 0 ORDER BY e.at, e.id""", (student,),
    )
    units = {}
    for unit, question, mode, at, passed in records:
        units.setdefault(unit, []).append((question, mode, at, passed))
    return units


def seen_items(conn, sid: str) -> dict[str, datetime]:
    return dict(conn.execute(
        """SELECT question_id, max(at) FROM p2_answer_log
           WHERE student_id = %s AND question_id IS NOT NULL GROUP BY question_id""", (sid,),
    ).fetchall())


def bank_metadata(conn, ids: set[str]) -> dict[str, dict]:
    if not ids:
        return {}
    rows = conn.execute(
        """SELECT q.id, q.format, cardinality(a.options), COALESCE(to_jsonb(q)->>'trust', 'proposed'),
                  (to_jsonb(q)->>'bank_version')::int, COALESCE((to_jsonb(q)->>'needs_figure')::bool, false),
                  (to_jsonb(q)->>'raw_difficulty')::int
           FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id WHERE q.id = ANY(%s)""",
        (sorted(ids),),
    )
    fields = ("format", "options", "trust", "version", "needs_figure", "raw")
    return {question: dict(zip(fields, fields_values, strict=True)) for question, *fields_values in rows}


def bank_version(conn) -> int:
    if conn.execute("SELECT to_regclass('bank_releases')").fetchone()[0] is None:
        return 1
    return conn.execute("SELECT COALESCE(max(version), 1) FROM bank_releases").fetchone()[0]


def config_version(conn: psycopg.Connection, version: int) -> Config:
    return Config.from_json(conn.execute('SELECT "values" FROM p2_config WHERE version = %s', (version,)).fetchone()[0])


def fsrs_version(conn: psycopg.Connection, version: int) -> tuple[float, ...]:
    return tuple(conn.execute("SELECT weights FROM p2_fsrs_params WHERE version = %s", (version,)).fetchone()[0])


def review_rows(conn: psycopg.Connection) -> list[tuple[str, str, datetime, bool, int, str]]:
    """(student, skill, at, passed, grade, event_id) for every FSRS review, in time order: the tuner's input."""
    return conn.execute("""SELECT student_id, skill_id, at, fsrs_grade > 1, fsrs_grade, event_id FROM p2_answer_log
                           WHERE fsrs_review ORDER BY student_id, skill_id, at, id""").fetchall()
