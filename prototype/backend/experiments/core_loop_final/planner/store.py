"""Postgres reads and writes for prototype 2. The only module that talks to the database.

Reads stream 4's graph (kg_* tables and views, kg/SCHEMA.md); writes the p2_* tables (schema.sql). Postgres only:
DATABASE_URL must be a postgresql:// URL (experiments/prototype_2/pg_setup.sh prints one).
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from math import ceil
from pathlib import Path

import psycopg

from experiments.core_loop_final.planner.config import Config
from experiments.core_loop_final.planner.mastery import SkillState
from experiments.core_loop_final.planner.memory import MemoryState
from experiments.core_loop_final.planner.prior import CourseGrade

SCHEMA = Path(__file__).with_name("schema.sql")


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        raise RuntimeError("prototype 2 runs on Postgres only: set DATABASE_URL (experiments/prototype_2/pg_setup.sh)")
    return url


def connect(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or database_url())


def migrate(conn: psycopg.Connection) -> None:
    from experiments.core_loop_final.planner import minor_catalogue

    conn.execute(SCHEMA.read_text(encoding="utf-8"))
    minor_catalogue.seed(conn)
    conn.commit()


# ------------------------------------------------------------------------------------------------ versions

def active_config(conn: psycopg.Connection) -> tuple[int, Config]:
    """The active config; the defaults are inserted as version 1 the first time."""
    row = conn.execute('SELECT version, "values" FROM cl_p2_config WHERE active').fetchone()
    if row is None:
        row = conn.execute('INSERT INTO cl_p2_config (active, note, "values") VALUES (true, %s, %s) '
                           'RETURNING version, "values"', ("defaults", json.dumps(Config().to_json()))).fetchone()
        conn.commit()
    return row[0], Config.from_json(row[1])


def active_fsrs(conn: psycopg.Connection) -> tuple[int, tuple[float, ...]]:
    """The active FSRS-6 weights; the stock defaults (engine/fsrs.py) are inserted the first time."""
    row = conn.execute("SELECT version, weights FROM cl_p2_fsrs_params WHERE active").fetchone()
    if row is None:
        from experiments.core_loop_final.fsrs.fsrs import DEFAULT_WEIGHTS
        row = conn.execute("INSERT INTO cl_p2_fsrs_params (active, weights, meta) VALUES (true, %s, %s) "
                           "RETURNING version, weights",
                           (list(DEFAULT_WEIGHTS), json.dumps({"source": "FSRS-6 stock defaults"}))).fetchone()
        conn.commit()
    return row[0], tuple(row[1])


def adopt_fsrs(conn: psycopg.Connection, weights: list[float], meta: dict) -> int:
    """Make a new weight set the active one, in one transaction."""
    with conn.transaction():
        conn.execute("UPDATE cl_p2_fsrs_params SET active = false WHERE active")
        return conn.execute("INSERT INTO cl_p2_fsrs_params (active, weights, meta) VALUES (true, %s, %s) "
                            "RETURNING version", (weights, json.dumps(meta))).fetchone()[0]


def adopt_items(conn: psycopg.Connection, rows: list[tuple[str, float, float, int]], meta: dict) -> int:
    """Make a new set of question difficulties the active one, in one transaction. rows: (question, b, var, n)."""
    with conn.transaction():
        conn.execute("UPDATE cl_p2_item_version SET active = false WHERE active")
        v = conn.execute("INSERT INTO cl_p2_item_version (active, meta) VALUES (true, %s) RETURNING version",
                         (json.dumps(meta),)).fetchone()[0]
        with conn.cursor().copy("COPY cl_p2_item_param (version, question_id, b, var, n_answers) FROM STDIN") as cp:
            for q, b, var, n in rows:
                cp.write_row((v, q, b, var, n))
    return v


# ------------------------------------------------------------------------------------------------ questions

def seed_items(conn: psycopg.Connection, cfg: Config) -> int:
    """Write down a starting difficulty for every question not seen before, from stream 4's 1 to 10 rank. Once written
    it never changes: the rank is relative and shifts when questions are added, so only real answers move it after."""
    n = conn.execute("""INSERT INTO cl_p2_item_seed (question_id, rank, prior_b)
                        SELECT q.id, q.difficulty, COALESCE((q.difficulty - %s) / %s, 0)
                        FROM kg_questions q JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'
                        ON CONFLICT (question_id) DO NOTHING""", (cfg.diff_mid, cfg.diff_scale)).rowcount
    conn.commit()
    return n


def item_seeds(conn: psycopg.Connection) -> dict[str, float]:
    return dict(conn.execute("SELECT question_id, prior_b FROM cl_p2_item_seed").fetchall())


def item_seeds_one(conn: psycopg.Connection, question_id: str) -> float:
    return conn.execute("SELECT prior_b FROM cl_p2_item_seed WHERE question_id = %s", (question_id,)).fetchone()[0]


def active_items(conn: psycopg.Connection) -> int:
    """The active question-difficulty version. Version 1 is empty: every question at its seed."""
    row = conn.execute("SELECT version FROM cl_p2_item_version WHERE active").fetchone()
    if row is None:
        row = conn.execute("INSERT INTO cl_p2_item_version (active, meta) VALUES (true, %s) RETURNING version",
                           (json.dumps({"source": "seeds only", "through_log_id": 0}),)).fetchone()
        conn.commit()
    return row[0]


def item_version(conn: psycopg.Connection, version: int) -> tuple[dict[str, tuple[float, float, int]], dict]:
    """({question: (b, var, n_answers)}, meta) for one version."""
    rows = conn.execute("SELECT question_id, b, var, n_answers FROM cl_p2_item_param WHERE version = %s",
                        (version,)).fetchall()
    meta = conn.execute("SELECT meta FROM cl_p2_item_version WHERE version = %s", (version,)).fetchone()[0]
    return {q: (b, var, n) for q, b, var, n in rows}, meta


def calibration_rows(conn: psycopg.Connection, after_id: int) -> list[tuple]:
    """Answers that count (single questions, weight > 0) logged after `after_id`, in log order:
    (id, question, y, weight, a, c, theta_before, var_before, recall_before, config_version)."""
    return conn.execute("""SELECT id, question_id, y, weight, a, c, theta_before, var_before, recall_before,
                                  config_version
                           FROM cl_p2_answer_log WHERE kind = 'answer' AND weight > 0 AND question_id IS NOT NULL
                             AND independent_recall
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


class KG:
    """Read-only view of stream 4's graph, cached per instance. Skills are always canonical ids."""

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn
        self._canon: dict[str, str] | None = None
        self._courses: dict[str, frozenset[str]] | None = None
        self._memo: dict = {}

    def _q(self, sql: str, args: tuple = ()) -> list[tuple]:
        return self.conn.execute(sql, args).fetchall()

    def canonical(self, skill_id: str) -> str:
        if self._canon is None:
            self._canon = dict(self._q("SELECT skill, canonical FROM kg_skill_canonical"))
        if skill_id not in self._canon:
            raise KeyError(f"unknown skill {skill_id!r}")
        return self._canon[skill_id]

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

    def study_material(self, skills: tuple[str, ...]) -> tuple[dict, dict]:
        """Keyed practice questions and linked notes for canonical skills."""
        questions: dict[str, list[tuple[str, str]]] = {}
        for skill, item, fmt in self._q(
            """SELECT DISTINCT k.canonical, q.id, q.format FROM kg_edges e
               JOIN kg_skill_canonical k ON k.skill = e.dst
               JOIN kg_questions q ON q.id = e.src
               JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'
               JOIN kg_answers a ON a.question_id = q.id
               WHERE e.type = 'tests' AND k.canonical = ANY(%s)
                 AND q.format IN ('mcq', 'msq', 'numeric')
                 AND NULLIF(btrim(q.question_text), '') IS NOT NULL
                 AND NULLIF(btrim(a.answer), '') IS NOT NULL
                 AND to_jsonb(q)->>'trust' IN ('machine-checked', 'person-checked', 'calibrated')
                 AND NOT COALESCE((to_jsonb(q)->>'needs_figure')::boolean, false)
               ORDER BY 1, 2""", (list(skills),)
        ):
            questions.setdefault(skill, []).append((item, fmt))
        notes: dict[str, list[str]] = {}
        for skill, item in self._q(
            """SELECT DISTINCT k.canonical, n.id FROM kg_edges e
               JOIN kg_skill_canonical k ON k.skill = e.dst
               JOIN kg_notes n ON n.id = e.src
               WHERE e.type = 'covers' AND k.canonical = ANY(%s)
                 AND NULLIF(btrim(n.note_text), '') IS NOT NULL
               ORDER BY 1, 2""", (list(skills),)
        ):
            notes.setdefault(skill, []).append(item)
        return questions, notes

    @_memo
    def course_questions(self, skill_id: str) -> tuple[str, ...]:
        """Every question on the skills defined by the same course as this skill."""
        return tuple(r[0] for r in self._q("""SELECT DISTINCT e.src FROM kg_skills s
                                              JOIN kg_skills t ON t.course_id = s.course_id
                                              JOIN kg_edges e ON e.dst = t.id AND e.type = 'tests'
                                              JOIN kg_nodes n ON n.id = e.src AND n.kind = 'question'
                                              WHERE s.id = %s ORDER BY 1""", (skill_id,)))

    def courses(self, skill_id: str) -> frozenset[str]:
        """Every course that teaches the skill or a duplicate of it (walks part_of up). kg_node_courses is a
        recursive view that costs the same for one skill as for all, so every skill is read in one query."""
        if self._courses is None:
            by: dict[str, set[str]] = {}
            for skill, course in self._q("""SELECT DISTINCT k.canonical, c.course_id FROM kg_skill_canonical k
                                            JOIN kg_node_courses c ON c.node_id = k.skill"""):
                by.setdefault(skill, set()).add(course)
            self._courses = {k: frozenset(v) for k, v in by.items()}
        return self._courses.get(skill_id, frozenset())

    def _prereq_maps(self) -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
        """Every skill's prerequisites and dependents as canonical leaf skills, read in three queries: a `requires`
        edge to a topic means all the skills under it (part_of walked down)."""
        if "_pre" not in self._memo:
            canon = dict(self._q("SELECT skill, canonical FROM kg_skill_canonical"))
            children: dict[str, list[str]] = {}
            for child, parent in self._q("SELECT src, dst FROM kg_edges WHERE type = 'part_of'"):
                children.setdefault(parent, []).append(child)

            def leaves(node: str) -> set[str]:
                out, todo, seen = set(), [node], set()
                while todo:
                    n = todo.pop()
                    if n in seen:
                        continue
                    seen.add(n)
                    if n in canon:
                        out.add(canon[n])
                    todo += children.get(n, [])
                return out

            pre: dict[str, set[str]] = {}
            for src, dst in self._q("SELECT src, dst FROM kg_edges WHERE type = 'requires' ORDER BY src, dst"):
                if src not in canon:
                    continue
                k = canon[src]
                pre.setdefault(k, set()).update(x for x in leaves(dst) if x != k)
            dep: dict[str, set[str]] = {}
            for k, ps in pre.items():
                for p in ps:
                    dep.setdefault(p, set()).add(k)
            self._memo["_pre"] = ({k: tuple(sorted(v)) for k, v in pre.items()},
                                  {k: tuple(sorted(v)) for k, v in dep.items()})
        return self._memo["_pre"]

    def prereqs(self, skill_id: str) -> tuple[str, ...]:
        """The skill's prerequisites as canonical leaf skills: a `requires` edge to a topic means all its skills."""
        return self._prereq_maps()[0].get(skill_id, ())

    def dependents(self, skill_id: str) -> tuple[str, ...]:
        """The skills that list this one as a prerequisite."""
        return self._prereq_maps()[1].get(skill_id, ())

    def within(self, skill_id: str, hops: int, up: bool) -> dict[str, int]:
        """Skills reachable in at most `hops` steps along prerequisites (up=True) or dependents, with their distance."""
        step = self.prereqs if up else self.dependents
        dist, frontier = {}, [skill_id]
        for h in range(1, hops + 1):
            nxt = []
            for k in frontier:
                for x in step(k):
                    if x != skill_id and x not in dist:
                        dist[x] = h
                        nxt.append(x)
            frontier = nxt
        return dist

    def area(self, skill_id: str) -> str | None:
        """The skill's area for the diagnostic's spread and the student's own level: its first course by id."""
        cs = self.courses(skill_id)
        return min(cs) if cs else None

    def goal_needs(self, goal_id: str) -> dict[str, float]:
        """The goal's target skills (canonical) and weights through `needs` edges; duplicates keep the larger weight."""
        if ("_needs", goal_id) not in self._memo:
            out: dict[str, float] = {}
            for skill, w in self._q("""SELECT k.canonical, e.w FROM kg_edges e
                                       JOIN kg_skill_canonical k ON k.skill = e.dst
                                       WHERE e.type = 'needs' AND e.src = %s ORDER BY 1""", (goal_id,)):
                out[skill] = max(out.get(skill, 0.0), float(w if w is not None else 1.0))
            self._memo[("_needs", goal_id)] = out
        return self._memo[("_needs", goal_id)]

    def goals(self) -> tuple[str, ...]:
        return tuple(r[0] for r in self._q("SELECT id FROM kg_goals ORDER BY id"))

    def core_courses(self) -> dict[str, tuple[int | None, frozenset[str]]]:
        """Compulsory courses: id -> (programme semester, programmes)."""
        if "_core" not in self._memo:
            self._memo["_core"] = {c: (sem, frozenset(progs or ())) for c, sem, progs in self._q(
                "SELECT id, semester, programmes FROM kg_courses WHERE course_type = 'Core' ORDER BY id")}
        return self._memo["_core"]

    def course_skills(self, course_id: str) -> tuple[str, ...]:
        """Every canonical skill a course teaches (the inverse of courses())."""
        if "_cskills" not in self._memo:
            self.courses("")
            by: dict[str, set[str]] = {}
            for k, cs in self._courses.items():
                for c in cs:
                    by.setdefault(c, set()).add(k)
            self._memo["_cskills"] = {c: tuple(sorted(v)) for c, v in by.items()}
        return self._memo["_cskills"].get(course_id, ())

    def quick_questions(self, skill_id: str, formats: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
        """(question, format) for every question of a quick format that tests the skill, by id."""
        key = ("_quick", formats)
        if key not in self._memo:
            by: dict[str, list[tuple[str, str]]] = {}
            for skill, q, fmt in self._q("""SELECT DISTINCT k.canonical, e.src, q.format FROM kg_edges e
                                            JOIN kg_skill_canonical k ON k.skill = e.dst
                                            JOIN kg_questions q ON q.id = e.src
                                            JOIN kg_nodes n ON n.id = e.src AND n.kind = 'question'
                                            WHERE e.type = 'tests' AND q.format = ANY(%s) ORDER BY 1, 2""",
                                         (list(formats),)):
                by.setdefault(skill, []).append((q, fmt))
            self._memo[key] = {k: tuple(v) for k, v in by.items()}
        return self._memo[key].get(skill_id, ())


# ------------------------------------------------------------------------------------------------ students

def ensure_student(conn: psycopg.Connection, student_id: str) -> None:
    conn.execute("INSERT INTO cl_p2_student (student_id) VALUES (%s) ON CONFLICT DO NOTHING", (student_id,))


def require_minor_course_memberships(conn: psycopg.Connection, memberships: Iterable[tuple[str, str]]) -> None:
    """Reject course and minor pairs outside the published curriculum."""
    pairs = sorted(set(memberships))
    if not pairs:
        return
    minors, courses = map(list, zip(*pairs))
    invalid = conn.execute(
        """SELECT proposed.course_id, COALESCE(minor.title, proposed.minor_id)
           FROM unnest(%s::text[], %s::text[]) AS proposed(minor_id, course_id)
           LEFT JOIN cl_p2_minor minor ON minor.minor_id = proposed.minor_id
           LEFT JOIN cl_p2_minor_requirement req
             ON req.minor_id = proposed.minor_id AND req.course_id = proposed.course_id
           WHERE req.course_id IS NULL
           ORDER BY proposed.minor_id, proposed.course_id LIMIT 1""", (minors, courses),
    ).fetchone()
    if invalid:
        course, minor = invalid
        raise ValueError(f"{course} is not an option for the {minor} minor")


def set_grades(conn: psycopg.Connection, student_id: str, grades: list[CourseGrade], source: str = "record",
               recorded_at: datetime | None = None) -> None:
    """`recorded_at`: when we learned the grade. None means known from the day the course ended (seed records)."""
    ensure_student(conn, student_id)
    conn.execute("SELECT student_id FROM cl_p2_student WHERE student_id = %s FOR UPDATE", (student_id,))
    minor_ids = {g.minor_id for g in grades if g.minor_id is not None}
    if minor_ids:
        minor_ids.update(row[0] for row in conn.execute(
            "SELECT DISTINCT minor_id FROM cl_p2_course_grade WHERE student_id = %s AND minor_id IS NOT NULL",
            (student_id,),
        ).fetchall())
        if len(minor_ids) > 1:
            raise ValueError("a student may take only one minor")
        require_minor_course_memberships(conn, ((g.minor_id, g.course_id) for g in grades if g.minor_id is not None))
    for g in grades:
        row = conn.execute("""INSERT INTO cl_p2_course_grade
                        (student_id, course_id, grade, completed_at, source, recorded_at, minor_id, semester, summer)
                        SELECT %(student)s, %(course)s, %(grade)s, %(done)s, %(source)s, %(known)s,
                               %(minor)s, %(semester)s, %(summer)s
                        WHERE NOT EXISTS (
                            SELECT 1 FROM cl_p2_course_grade
                            WHERE student_id = %(student)s AND course_id = %(course)s
                              AND minor_id IS DISTINCT FROM %(minor)s
                        )
                        ON CONFLICT (student_id, course_id, completed_at) DO UPDATE SET grade = EXCLUDED.grade,
                        source = EXCLUDED.source,
                        recorded_at = CASE
                            WHEN cl_p2_course_grade.grade IS DISTINCT FROM EXCLUDED.grade THEN EXCLUDED.recorded_at
                            WHEN cl_p2_course_grade.recorded_at IS NULL OR EXCLUDED.recorded_at IS NULL THEN NULL
                            ELSE LEAST(cl_p2_course_grade.recorded_at, EXCLUDED.recorded_at)
                        END,
                        semester = COALESCE(EXCLUDED.semester, cl_p2_course_grade.semester),
                        summer = CASE WHEN EXCLUDED.semester IS NULL THEN cl_p2_course_grade.summer ELSE EXCLUDED.summer END
                        RETURNING course_id""",
                     {"student": student_id, "course": g.course_id, "grade": g.grade, "done": g.completed_at,
                      "source": source, "known": recorded_at, "minor": g.minor_id, "semester": g.semester,
                      "summer": g.summer}).fetchone()
        if row is None:
            raise ValueError(f"{g.course_id} already belongs to a different transcript")


def grades(conn: psycopg.Connection, student_id: str, known_at: datetime | None = None) -> list[CourseGrade]:
    """The student's major grades, optionally restricted to what we knew by a given time."""
    sql = ("SELECT DISTINCT ON (course_id) course_id, grade, completed_at FROM cl_p2_course_grade "
           "WHERE student_id = %s AND minor_id IS NULL")
    args: tuple = (student_id,)
    if known_at is not None:
        sql += " AND COALESCE(recorded_at, completed_at) <= %s"
        args += (known_at,)
    rows = conn.execute(sql + " ORDER BY course_id, completed_at DESC", args)
    return [CourseGrade(c, float(g), at) for c, g, at in rows]


@dataclass(frozen=True)
class Profile:
    programme: str | None = None
    year: int | None = None
    semester: int | None = None
    not_passed: tuple[str, ...] = ()
    hours_per_week: float | None = None
    session_minutes: float | None = None
    constraints: dict = field(default_factory=dict, compare=False)


@dataclass(frozen=True)
class Goal:
    goal_id: str
    leading: bool


@dataclass(frozen=True)
class Facts:
    """What we knew about a student at one moment (ONBOARDING.md 2)."""
    grades: tuple[CourseGrade, ...] = ()
    profile: Profile = Profile()
    goals: tuple[Goal, ...] = ()
    claims: dict[str, str] = field(default_factory=dict, compare=False)  # target (skill or course) -> level


def set_profile(conn: psycopg.Connection, student_id: str, at: datetime, programme: str | None = None,
                year: int | None = None, semester: int | None = None, not_passed: list[str] | None = None,
                hours_per_week: float | None = None, session_minutes: float | None = None,
                constraints: dict | None = None) -> None:
    """A new profile row: fields left None keep their previous value."""
    ensure_student(conn, student_id)
    old = profile_at(conn, student_id, at)
    new = Profile(programme if programme is not None else old.programme,
                  year if year is not None else old.year,
                  semester if semester is not None else old.semester,
                  tuple(not_passed) if not_passed is not None else old.not_passed,
                  hours_per_week if hours_per_week is not None else old.hours_per_week,
                  session_minutes if session_minutes is not None else old.session_minutes,
                  constraints if constraints is not None else old.constraints)
    conn.execute("""INSERT INTO cl_p2_student_profile (student_id, recorded_at, programme, year, semester, not_passed,
                    hours_per_week, session_minutes, constraints) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (student_id, recorded_at) DO UPDATE SET programme = EXCLUDED.programme,
                    year = EXCLUDED.year, semester = EXCLUDED.semester, not_passed = EXCLUDED.not_passed,
                    hours_per_week = EXCLUDED.hours_per_week, session_minutes = EXCLUDED.session_minutes,
                    constraints = EXCLUDED.constraints""",
                 (student_id, at, new.programme, new.year, new.semester, list(new.not_passed), new.hours_per_week,
                  new.session_minutes, json.dumps(new.constraints)))


def profile_at(conn: psycopg.Connection, student_id: str, at: datetime) -> Profile:
    row = conn.execute("""SELECT programme, year, semester, not_passed, hours_per_week, session_minutes, constraints
                          FROM cl_p2_student_profile WHERE student_id = %s AND recorded_at <= %s
                          ORDER BY recorded_at DESC LIMIT 1""", (student_id, at)).fetchone()
    if row is None:
        return Profile()
    prog, year, sem, np_, hours, mins, cons = row
    return Profile(prog, year, sem, tuple(np_ or ()), hours, mins, cons or {})


def set_goal(conn: psycopg.Connection, student_id: str, goal_id: str, at: datetime, leading: bool = False,
             active: bool = True) -> None:
    ensure_student(conn, student_id)
    conn.execute("""INSERT INTO cl_p2_goal (student_id, goal_id, recorded_at, active, is_leading)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (student_id, goal_id, recorded_at) DO UPDATE SET active = EXCLUDED.active,
                    is_leading = EXCLUDED.is_leading""", (student_id, goal_id, at, active, leading))


def goals_at(conn: psycopg.Connection, student_id: str, at: datetime) -> tuple[Goal, ...]:
    """Active goals then, the leading one first, then by id."""
    rows = conn.execute("""SELECT DISTINCT ON (goal_id) goal_id, active, is_leading FROM cl_p2_goal
                           WHERE student_id = %s AND recorded_at <= %s
                           ORDER BY goal_id, recorded_at DESC""", (student_id, at)).fetchall()
    gs = [Goal(g, lead) for g, act, lead in rows if act]
    return tuple(sorted(gs, key=lambda g: (not g.leading, g.goal_id)))


def set_claim(conn: psycopg.Connection, student_id: str, target_id: str, level: str, at: datetime) -> None:
    ensure_student(conn, student_id)
    conn.execute("""INSERT INTO cl_p2_claim (student_id, target_id, recorded_at, level) VALUES (%s, %s, %s, %s)
                    ON CONFLICT (student_id, target_id, recorded_at) DO UPDATE SET level = EXCLUDED.level""",
                 (student_id, target_id, at, level))


def claims_at(conn: psycopg.Connection, student_id: str, at: datetime) -> dict[str, str]:
    rows = conn.execute("""SELECT DISTINCT ON (target_id) target_id, level FROM cl_p2_claim
                           WHERE student_id = %s AND recorded_at <= %s
                           ORDER BY target_id, recorded_at DESC""", (student_id, at)).fetchall()
    return {t: lv for t, lv in rows if lv != "withdrawn"}


def facts_at(conn: psycopg.Connection, student_id: str, at: datetime) -> Facts:
    return Facts(tuple(grades(conn, student_id, at)), profile_at(conn, student_id, at),
                 goals_at(conn, student_id, at), claims_at(conn, student_id, at))


class FactsHistory:
    """Every fact row of one student read once, so a replay can ask for the facts at each event without a query.
    Gives the same answers as facts_at."""

    def __init__(self, conn: psycopg.Connection, student_id: str):
        self.grades = conn.execute("""SELECT course_id, grade, completed_at, COALESCE(recorded_at, completed_at)
                                      FROM cl_p2_course_grade WHERE student_id = %s AND minor_id IS NULL
                                      ORDER BY course_id, completed_at DESC""",
                                   (student_id,)).fetchall()
        self.profiles = conn.execute("""SELECT recorded_at, programme, year, semester, not_passed, hours_per_week,
                                        session_minutes, constraints FROM cl_p2_student_profile WHERE student_id = %s
                                        ORDER BY recorded_at""", (student_id,)).fetchall()
        self.goals = conn.execute("""SELECT goal_id, recorded_at, active, is_leading FROM cl_p2_goal WHERE student_id = %s
                                     ORDER BY goal_id, recorded_at""", (student_id,)).fetchall()
        self.claims = conn.execute("""SELECT target_id, recorded_at, level FROM cl_p2_claim WHERE student_id = %s
                                      ORDER BY target_id, recorded_at""", (student_id,)).fetchall()
        self._memo: dict[datetime, Facts] = {}

    def at(self, at: datetime) -> Facts:
        if at in self._memo:
            return self._memo[at]
        latest_grades = {}
        for code, grade, done, known in self.grades:
            if known <= at and code not in latest_grades:
                latest_grades[code] = CourseGrade(code, float(grade), done)
        gs = tuple(latest_grades.values())
        prof = Profile()
        for rec, prog, year, sem, np_, hours, mins, cons in self.profiles:
            if rec <= at:
                prof = Profile(prog, year, sem, tuple(np_ or ()), hours, mins, cons or {})
        last_goal: dict[str, tuple[bool, bool]] = {}
        for g, rec, act, lead in self.goals:
            if rec <= at:
                last_goal[g] = (act, lead)
        goals = tuple(sorted((Goal(g, lead) for g, (act, lead) in last_goal.items() if act),
                             key=lambda g: (not g.leading, g.goal_id)))
        last_claim: dict[str, str] = {}
        for t, rec, lv in self.claims:
            if rec <= at:
                last_claim[t] = lv
        out = Facts(gs, prof, goals, {t: lv for t, lv in last_claim.items() if lv != "withdrawn"})
        self._memo[at] = out
        return out


def onboarding_answers(conn: psycopg.Connection, student_id: str, *, independent_only: bool = False) -> list[tuple]:
    """Counted onboarding answers in log order: (skill, question, y, weight, b, c, at, time_spent_s)."""
    return conn.execute("""SELECT skill_id, question_id, y, weight, b, c, at, (event->>'time_spent_s')::float
                           FROM cl_p2_answer_log WHERE student_id = %s AND context = 'onboarding' AND kind = 'answer'
                             AND (NOT %s OR independent_recall)
                           ORDER BY id""", (student_id, independent_only)).fetchall()


def asked_questions(conn: psycopg.Connection, student_id: str) -> set[str]:
    return {r[0] for r in conn.execute("SELECT DISTINCT question_id FROM cl_p2_answer_log WHERE student_id = %s "
                                       "AND question_id IS NOT NULL", (student_id,)).fetchall()}


def student_scale(conn: psycopg.Connection, student_id: str) -> float:
    row = conn.execute("SELECT fsrs_scale FROM cl_p2_student WHERE student_id = %s", (student_id,)).fetchone()
    return float(row[0]) if row else 1.0


def set_student_scale(conn: psycopg.Connection, student_id: str, scale: float) -> None:
    conn.execute("UPDATE cl_p2_student SET fsrs_scale = %s WHERE student_id = %s", (scale, student_id))


# ------------------------------------------------------------------------------------------------ state

STATE_COLS = ("student_id, skill_id, theta, var, b_ref, fsrs_s, fsrs_d, last_review_at, passed_items, last_was_miss, "
              "n_answers, status, due_at, prior_source, updated_at, follow_up_at, review_session, missed_items, "
              "memory_from_course")


def _state(row: tuple) -> SkillState:
    (sid, skill, theta, var, b_ref, s, d, last, passed, miss, n, status, due, src, upd,
     follow_up, review_session, missed, memory_from_course) = row
    mem = MemoryState(s, d, last) if s is not None else None
    return SkillState(sid, skill, theta, var, b_ref, mem, tuple(passed), miss, n, status, due, src, upd,
                      follow_up, review_session, tuple(missed), memory_from_course)


def load_states(conn: psycopg.Connection, student_id: str, skills: list[str] | None = None,
                lock: bool = False) -> dict[str, SkillState]:
    sql = f"SELECT {STATE_COLS} FROM cl_p2_topic_state WHERE student_id = %s"
    args: tuple = (student_id,)
    if skills is not None:
        sql += " AND skill_id = ANY(%s)"
        args += (list(skills),)
    sql += " ORDER BY skill_id" + (" FOR UPDATE" if lock else "")
    return {r[1]: _state(r) for r in conn.execute(sql, args).fetchall()}


def save_state(conn: psycopg.Connection, s: SkillState, engine_version: str, config_version: int) -> None:
    m = s.memory
    conn.execute(
        f"""INSERT INTO cl_p2_topic_state ({STATE_COLS}, engine_version, config_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (student_id, skill_id) DO UPDATE SET theta = EXCLUDED.theta, var = EXCLUDED.var,
              b_ref = EXCLUDED.b_ref, fsrs_s = EXCLUDED.fsrs_s, fsrs_d = EXCLUDED.fsrs_d,
              last_review_at = EXCLUDED.last_review_at, passed_items = EXCLUDED.passed_items,
              last_was_miss = EXCLUDED.last_was_miss, n_answers = EXCLUDED.n_answers, status = EXCLUDED.status,
              due_at = EXCLUDED.due_at, prior_source = EXCLUDED.prior_source, updated_at = EXCLUDED.updated_at,
              follow_up_at = EXCLUDED.follow_up_at, review_session = EXCLUDED.review_session,
              missed_items = EXCLUDED.missed_items, memory_from_course = EXCLUDED.memory_from_course,
              engine_version = EXCLUDED.engine_version, config_version = EXCLUDED.config_version""",
        (s.student_id, s.skill_id, s.theta, s.var, s.b_ref, m.s if m else None, m.d if m else None,
         m.last_review_at if m else None, list(s.passed_items), s.last_was_miss, s.n_answers, s.status, s.due_at,
         s.prior_source, s.updated_at, s.follow_up_at, s.review_session, list(s.missed_items), s.memory_from_course,
         engine_version, config_version))


LOG_COLS = ("event_id, student_id, at, kind, question_id, skill_id, event, y, weight, note, a, b, c, p_before, "
            "theta_before, var_before, recall_before, theta_after, var_after, fsrs_review, fsrs_grade, fsrs_s_after, "
            "fsrs_d_after, status_before, status_after, due_before, due_after, config_version, fsrs_version, "
            "fsrs_scale, item_version, context, fsrs_from_course, independent_recall")


def append_log(conn: psycopg.Connection, row: dict) -> None:
    cols = [c.strip() for c in LOG_COLS.split(",")]
    vals = [json.dumps(row[c]) if c == "event" else row[c] for c in cols]
    conn.execute(f"INSERT INTO cl_p2_answer_log ({LOG_COLS}) VALUES ({', '.join(['%s'] * len(cols))})", vals)


def event_logged(conn: psycopg.Connection, event_id: str) -> bool:
    return conn.execute("SELECT EXISTS (SELECT 1 FROM cl_p2_answer_log WHERE event_id = %s)", (event_id,)).fetchone()[0]


def log_events(conn: psycopg.Connection, student_id: str) -> list[tuple[dict, int, int, float, int]]:
    """The student's events once each, in the order they were applied, with the config, FSRS weights, student scale
    and question difficulties they ran with: (raw event, config_version, fsrs_version, fsrs_scale, item_version)."""
    return conn.execute("""SELECT event, config_version, fsrs_version, fsrs_scale, item_version FROM cl_p2_answer_log
                           WHERE id IN (SELECT min(id) FROM cl_p2_answer_log WHERE student_id = %s GROUP BY event_id)
                           ORDER BY id""", (student_id,)).fetchall()


def config_version(conn: psycopg.Connection, version: int) -> Config:
    return Config.from_json(conn.execute('SELECT "values" FROM cl_p2_config WHERE version = %s', (version,)).fetchone()[0])


def fsrs_version(conn: psycopg.Connection, version: int) -> tuple[float, ...]:
    return tuple(conn.execute("SELECT weights FROM cl_p2_fsrs_params WHERE version = %s", (version,)).fetchone()[0])


def review_rows(conn: psycopg.Connection) -> list[tuple[str, str, datetime, bool, int, str, bool]]:
    """(student, skill, at, passed, grade, event_id, from_course) for every FSRS review, in time order: the tuner's
    input. from_course marks the first answer on a card a finished course started (ONBOARDING.md 4.5)."""
    return conn.execute("""SELECT student_id, skill_id, at, fsrs_grade > 1, fsrs_grade, event_id, fsrs_from_course
                           FROM cl_p2_answer_log WHERE fsrs_review ORDER BY student_id, skill_id, at, id""").fetchall()


def adopt_config(conn: psycopg.Connection, cfg: Config, note: str) -> int:
    """Make a new config the active one, in one transaction (the nightly prior fit)."""
    with conn.transaction():
        conn.execute("UPDATE cl_p2_config SET active = false WHERE active")
        return conn.execute('INSERT INTO cl_p2_config (active, note, "values") VALUES (true, %s, %s) RETURNING version',
                            (note, json.dumps(cfg.to_json()))).fetchone()[0]


def lock_week_student(conn, student: str) -> None:
    ensure_student(conn, student)
    conn.execute("SELECT student_id FROM cl_p2_student WHERE student_id = %s FOR UPDATE", (student,))


def week_history(conn, student: str, week_start) -> list[dict]:
    return [
        {"version": version, "planned_at": at, "plan": plan, "change": change}
        for version, at, plan, change in conn.execute(
            """SELECT version, planned_at, plan, change FROM cl_p2_week_plan
               WHERE student_id = %s AND week_start = %s ORDER BY version""", (student, week_start)
        ).fetchall()
    ]


def save_week(conn, student: str, week_start, version: int, at: datetime, plan: dict, change: dict) -> None:
    conn.execute(
        "INSERT INTO cl_p2_week_plan VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb)",
        (student, week_start, version, at, json.dumps(plan), json.dumps(change)),
    )


def week_answer_minutes(
    conn, student: str, start: datetime, end: datetime, *, offered_since: datetime | None = None,
) -> int:
    """Count each weekly answer once even when it updates multiple skills."""
    seconds, = conn.execute(
        """SELECT COALESCE(sum(seconds), 0) FROM (
               SELECT DISTINCT event_id, GREATEST(0, (event->>'time_spent_s')::float) AS seconds
               FROM cl_p2_answer_log
               WHERE student_id = %s AND at >= %s AND at <= %s AND event->>'context' = 'practice'
                 AND EXISTS (
                     SELECT 1 FROM cl_p2_week_plan w
                     WHERE w.student_id = %s AND w.planned_at <= cl_p2_answer_log.at
                       AND w.planned_at >= %s
                       AND w.plan->'blocks' @> jsonb_build_array(jsonb_build_object(
                           'item_id', cl_p2_answer_log.question_id, 'source', 'kg_questions'))
                 )
           ) answers""", (student, start, end, student, offered_since or start)
    ).fetchone()
    return ceil(seconds / 60)


def latest_week(conn, student: str, week_start) -> dict | None:
    row = conn.execute(
        """SELECT version, planned_at, plan, change FROM cl_p2_week_plan
           WHERE student_id = %s AND week_start = %s ORDER BY version DESC LIMIT 1""", (student, week_start)
    ).fetchone()
    if row is None:
        return None
    version, at, plan, change = row
    return {"version": version, "planned_at": at, "plan": plan, "change": change}
