"""Module 5: SQLite event store with replay and reset.

The evidence log is the source of truth; student_skill_state is a cache that replay rebuilds.
Change 1: replay uses the store's frozen Calibration, so replaying twice gives identical state.
Change 3: onboarding claims seed priors from the profile and never enter the log.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.academic_record import (
    ACADEMIC_RECORD_SCHEMA,
    AcademicRecordConflict,
    AcademicRecordEntry,
    AcademicRecordRow,
    project_academic_record,
)
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.normalizer import normalize_signal
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent, SkillKTState, StudentProfile

SCHEMA = """
CREATE TABLE students (student_id TEXT PRIMARY KEY, profile_json TEXT NOT NULL);
CREATE TABLE evidence_log (event_id INTEGER PRIMARY KEY, student_id TEXT NOT NULL, payload_json TEXT NOT NULL);
CREATE TABLE student_skill_state (student_id TEXT, skill_id TEXT, state_json TEXT NOT NULL,
                                  PRIMARY KEY (student_id, skill_id));
CREATE TABLE plan_versions (student_id TEXT, version INTEGER, trigger TEXT, trigger_event_id INTEGER,
                            plan_json TEXT NOT NULL, delta_json TEXT, PRIMARY KEY (student_id, version));
CREATE TABLE admin_log (id INTEGER PRIMARY KEY, action TEXT NOT NULL, payload_json TEXT NOT NULL);
""" + ACADEMIC_RECORD_SCHEMA + """
CREATE TABLE proof_preset (preset TEXT NOT NULL);
"""
CORE_TABLES = ("students", "evidence_log", "student_skill_state", "plan_versions", "admin_log")
TABLES = ("academic_record", *CORE_TABLES, "proof_preset")
RECORD_COLUMNS = tuple(AcademicRecordRow.model_fields)
INSERT_RECORD = (
    f"INSERT INTO academic_record ({', '.join(RECORD_COLUMNS)}) VALUES ({', '.join('?' for _ in RECORD_COLUMNS)})"
)
# proof_preset stores the preset used to compute cached topic states.



class Store:
    def __init__(self, kg: KnowledgeGraph, calib: Calibration, path: str | Path = ":memory:"):
        self.kg = kg
        self.calib = calib
        self.now_days: float | None = None  # set by a simulation clock; None = no projection
        self.db = sqlite3.connect(str(path))
        self.db.execute("PRAGMA foreign_keys = ON")
        self._create()

    def _create(self) -> None:
        for t in TABLES:
            self.db.execute(f"DROP TABLE IF EXISTS {t}")
        self.db.executescript(SCHEMA)

    # ---- reset and students ----

    def reset_all(self, students: list[dict]) -> None:
        """Drop all runtime state and restore the seed students with fresh priors."""
        self._create()
        for s in students:
            self.add_student(StudentProfile(**s))
        self.db.commit()

    def add_student(self, profile: StudentProfile) -> None:
        self.db.execute("INSERT INTO students VALUES (?, ?)", (profile.student_id, profile.model_dump_json()))
        self._write_states(profile.student_id, self.priors(profile))

    def profile(self, student_id: str) -> StudentProfile:
        row = self.db.execute("SELECT profile_json FROM students WHERE student_id=?", (student_id,)).fetchone()
        if row is None:
            raise KeyError(student_id)
        profile = StudentProfile.model_validate_json(row[0])
        return project_academic_record(profile, self.latest_academic_record(student_id))

    def update_profile(self, profile: StudentProfile) -> None:
        recorded = {row.course_code for row in self.latest_academic_record(profile.student_id)}
        legacy_courses = {code: grade for code, grade in profile.completed_courses.items() if code not in recorded}
        stored = profile.model_copy(update={"completed_courses": legacy_courses})
        self.db.execute(
            "UPDATE students SET profile_json=? WHERE student_id=?",
            (stored.model_dump_json(exclude={"credits_done_by_term"}), profile.student_id),
        )
        self.db.commit()

    # ---- academic record ----

    def latest_academic_record(self, student_id: str) -> list[AcademicRecordRow]:
        rows = self.db.execute(
            f"SELECT {', '.join(RECORD_COLUMNS)} FROM academic_record AS record "
            "WHERE student_id=? AND revision=("
            "SELECT MAX(revision) FROM academic_record "
            "WHERE student_id=record.student_id AND term=record.term AND course_code=record.course_code"
            ") ORDER BY term, course_code",
            (student_id,),
        )
        return [AcademicRecordRow(**dict(zip(RECORD_COLUMNS, row))) for row in rows]

    def academic_record_history(self, student_id: str, term: int, course_code: str) -> list[AcademicRecordRow]:
        rows = self.db.execute(
            f"SELECT {', '.join(RECORD_COLUMNS)} FROM academic_record "
            "WHERE student_id=? AND term=? AND course_code=? ORDER BY revision",
            (student_id, term, course_code),
        )
        return [AcademicRecordRow(**dict(zip(RECORD_COLUMNS, row))) for row in rows]

    def seed_academic_record(self, student_id: str, entries: list[AcademicRecordEntry]) -> None:
        """Install the initial transcript for a fresh student, and replay its priors once."""
        if not entries:
            return
        rows = [AcademicRecordRow(**entry.model_dump(), student_id=student_id, revision=1) for entry in entries]
        try:
            self.db.executemany(INSERT_RECORD, [tuple(getattr(row, col) for col in RECORD_COLUMNS) for row in rows])
            self.replay(student_id)
        except Exception:
            self.db.rollback()
            raise

    def add_academic_record(
        self, student_id: str, entry: AcademicRecordEntry, *,
        before_commit: Callable[[AcademicRecordRow], None] | None = None,
    ) -> AcademicRecordRow:
        return self._write_academic_record(student_id, entry, 0, before_commit)

    def edit_academic_record(
        self, student_id: str, entry: AcademicRecordEntry, *, expected_revision: int,
        before_commit: Callable[[AcademicRecordRow], None] | None = None,
    ) -> AcademicRecordRow:
        if expected_revision < 1:
            raise ValueError("expected revision must be positive")
        return self._write_academic_record(student_id, entry, expected_revision, before_commit)

    def _write_academic_record(
        self, student_id: str, entry: AcademicRecordEntry, expected_revision: int,
        before_commit: Callable[[AcademicRecordRow], None] | None,
    ) -> AcademicRecordRow:
        try:
            # Serialize record writes and their belief replays for this student.
            res = self.db.execute("UPDATE students SET profile_json=profile_json WHERE student_id=?", (student_id,))
            if res.rowcount == 0:
                raise KeyError(student_id)
            current = self.db.execute(
                "SELECT COALESCE(MAX(revision), 0) FROM academic_record WHERE student_id=? AND term=? AND course_code=?",
                (student_id, entry.term, entry.course_code),
            ).fetchone()[0]
            if current and not expected_revision:
                raise AcademicRecordConflict("academic record entry already exists")
            if current != expected_revision:
                raise AcademicRecordConflict(f"academic record revision is {current}, expected {expected_revision}")
            row = AcademicRecordRow(**entry.model_dump(), student_id=student_id, revision=current + 1)
            self.db.execute(INSERT_RECORD, tuple(getattr(row, col) for col in RECORD_COLUMNS))
            if before_commit is None:
                self.replay(student_id)
            else:
                self.replay(student_id, commit=False)
                before_commit(row)
                self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return row

    def _course_grade_pairs(self, profile: StudentProfile) -> dict[str, list[tuple[float, float]]]:
        pairs: dict[str, list[tuple[float, float]]] = {}
        for code, grade in sorted(profile.completed_courses.items()):
            course = self.kg.courses.get(code)
            if course:
                for skill, weight in course.teaches.items():
                    if weight >= 0.5:
                        pairs.setdefault(skill, []).append((grade, weight))
        return pairs

    def priors(self, profile: StudentProfile) -> dict[str, SkillKTState]:
        out = {}
        grades = self._course_grade_pairs(profile)
        for m in sorted(self.kg.micro):
            pairs = grades.get(m)
            grade = kt.combine_grades(pairs) if pairs else None
            st = kt.init_skill(m, self.calib, profile, course_grade=grade)
            # a passed course is "completed", not "proven" (T3): it needs a check before it counts
            st.module_completed = grade is not None
            st.course_credited = grade is not None
            out[m] = st
        return out

    # ---- state ----

    def proof_preset(self) -> str | None:
        """The preset the stored topic states were computed under, or None (a fresh or older store)."""
        row = self.db.execute("SELECT preset FROM proof_preset").fetchone()
        return row[0] if row else None

    def set_proof_preset(self, name: str) -> None:
        self.db.execute("DELETE FROM proof_preset")
        self.db.execute("INSERT INTO proof_preset VALUES (?)", (name,))
        self.db.commit()

    def _write_states(self, student_id: str, states: dict[str, SkillKTState]) -> None:
        self.db.executemany(
            "INSERT OR REPLACE INTO student_skill_state VALUES (?, ?, ?)",
            [(student_id, k, s.model_dump_json()) for k, s in sorted(states.items())],
        )

    def states(self, student_id: str) -> dict[str, SkillKTState]:
        rows = self.db.execute(
            "SELECT skill_id, state_json FROM student_skill_state WHERE student_id=? ORDER BY skill_id", (student_id,)
        )
        states = {k: SkillKTState.model_validate_json(j) for k, j in rows}
        legacy = [s for s in states.values() if s.course_credited is None and s.module_completed]
        if legacy:
            credited = self._course_grade_pairs(self.profile(student_id))
            for s in legacy:
                s.course_credited = s.skill_id in credited
        return states

    def planning_states(self, student_id: str) -> dict[str, SkillKTState]:
        """What the planner should believe now: the stored states, projected to `now_days` when a clock is set."""
        raw = self.states(student_id)
        if self.now_days is None:
            return raw
        return {k: kt.project_state_at(v, self.now_days, self.calib) for k, v in raw.items()}

    def state(self, student_id: str, skill_id: str) -> SkillKTState:
        return self.states(student_id)[skill_id]

    @staticmethod
    def _apply(state: SkillKTState, e: EvidenceEvent, calib: Calibration) -> SkillKTState:
        y, w, completion = normalize_signal(e)
        if completion:
            return kt.mark_completed(state, e.timestamp_days)
        if e.proof is None:
            return kt.update_skill(state, y, w, e.item_id, e.timestamp_days, calib)
        return kt.update_skill(state, y, w, e.item_id, e.timestamp_days, calib, proof=e.proof)

    # ---- events ----

    def append_event(self, e: EvidenceEvent) -> tuple[EvidenceEvent, SkillKTState, SkillKTState]:
        """Log the event (the store assigns its id) and update the cached state. Returns (event, prev, new)."""
        if e.node_id not in self.kg.micro:
            raise ValueError(f"unknown micro-topic {e.node_id}")
        nxt = self.db.execute("SELECT COALESCE(MAX(event_id), 0) + 1 FROM evidence_log").fetchone()[0]
        e = e.model_copy(update={"event_id": nxt})
        self.db.execute("INSERT INTO evidence_log VALUES (?, ?, ?)", (nxt, e.student_id, e.model_dump_json()))
        prev = self.state(e.student_id, e.node_id)
        new = self._apply(prev, e, self.calib)
        self._write_states(e.student_id, {e.node_id: new})
        self.db.commit()
        return e, prev, new

    def events(self, student_id: str) -> list[EvidenceEvent]:
        rows = self.db.execute(
            "SELECT payload_json FROM evidence_log WHERE student_id=? ORDER BY event_id", (student_id,)
        )
        return [EvidenceEvent.model_validate_json(r[0]) for r in rows]

    def replay(self, student_id: str, *, commit: bool = True) -> dict[str, SkillKTState]:
        """Rebuild a student's state from priors and the log, in event order."""
        states = self.priors(self.profile(student_id))
        for e in self.events(student_id):
            states[e.node_id] = self._apply(states[e.node_id], e, self.calib)
        self._write_states(student_id, states)
        if commit:
            self.db.commit()
        return states

    def admin_edit_and_replay(self, student_id: str, event_id: int, new_score: float) -> dict[str, SkillKTState]:
        row = self.db.execute(
            "SELECT payload_json FROM evidence_log WHERE event_id=? AND student_id=?", (event_id, student_id)
        ).fetchone()
        if row is None:
            raise KeyError(f"no event {event_id} for {student_id}")
        e = EvidenceEvent.model_validate_json(row[0]).model_copy(update={"raw_score": new_score})
        self.db.execute("UPDATE evidence_log SET payload_json=? WHERE event_id=?", (e.model_dump_json(), event_id))
        self.log_admin("edit_score", {"student_id": student_id, "event_id": event_id, "new_score": new_score})
        return self.replay(student_id)

    def log_admin(self, action: str, payload: dict) -> None:
        self.db.execute(
            "INSERT INTO admin_log (action, payload_json) VALUES (?, ?)", (action, json.dumps(payload, sort_keys=True))
        )

    # ---- plans ----

    def save_plan(
        self, student_id: str, plan: dict, trigger: str, event_id: int | None, delta: dict | None, *, commit: bool = True
    ) -> int:
        v = self.db.execute(
            "SELECT COALESCE(MAX(version), 0) + 1 FROM plan_versions WHERE student_id=?", (student_id,)
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO plan_versions VALUES (?, ?, ?, ?, ?, ?)",
            (
                student_id,
                v,
                trigger,
                event_id,
                json.dumps(plan, sort_keys=True),
                json.dumps(delta, sort_keys=True) if delta is not None else None,
            ),
        )
        if commit:
            self.db.commit()
        return v

    def latest_plan(self, student_id: str) -> tuple[int, dict] | None:
        row = self.db.execute(
            "SELECT version, plan_json FROM plan_versions WHERE student_id=? ORDER BY version DESC LIMIT 1",
            (student_id,),
        ).fetchone()
        return (row[0], json.loads(row[1])) if row else None

    def plan_history(self, student_id: str) -> list[dict]:
        rows = self.db.execute(
            "SELECT version, trigger, delta_json FROM plan_versions WHERE student_id=? ORDER BY version",
            (student_id,),
        )
        return [{"version": v, "trigger": t, "delta": json.loads(d) if d else None} for v, t, d in rows]

    def dump(self) -> str:
        """Every runtime table as one string, to check that reset restores the exact start state."""
        return "\n".join(f"{t}: {self.db.execute(f'SELECT * FROM {t} ORDER BY 1, 2').fetchall()}" for t in TABLES if t != 'proof_preset')
