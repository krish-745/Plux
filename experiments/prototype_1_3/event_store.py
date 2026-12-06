"""Module 5: SQLite event store with replay and reset.

The evidence log is the source of truth; student_skill_state is a cache that replay rebuilds.
Change 1: replay uses the store's frozen Calibration, so replaying twice gives identical state.
Change 3: onboarding claims seed priors from the profile and never enter the log.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

from experiments.prototype_1_3 import daily_review
from experiments.prototype_1_3 import diagnostic
from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.academic_record import (
    ACADEMIC_RECORD_SCHEMA,
    AcademicRecordConflict,
    AcademicRecordEntry,
    AcademicRecordRow,
    project_academic_record,
    record_cpi,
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
CREATE TABLE proof_preset (preset TEXT NOT NULL);
""" + ACADEMIC_RECORD_SCHEMA + daily_review.TABLES_SQL
CORE_TABLES = ("students", "evidence_log", "student_skill_state", "plan_versions", "admin_log")
TABLES = ("academic_record", *CORE_TABLES, *daily_review.LOG_TABLES, "proof_preset")
RECORD_COLUMNS = tuple(AcademicRecordRow.model_fields)
INSERT_RECORD = (
    f"INSERT INTO academic_record ({', '.join(RECORD_COLUMNS)}) VALUES ({', '.join('?' for _ in RECORD_COLUMNS)})"
)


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

    @contextmanager
    def write_batch(self):
        """Commit an evidence replay and its verified plan together."""
        self._batch = True
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        finally:
            self._batch = False

    def _commit(self) -> None:
        if not getattr(self, "_batch", False):
            self.db.commit()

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
        self._commit()

    def topic_prior(self, profile: StudentProfile, topic: str) -> SkillKTState:
        completions = [
            (grade, self.kg.courses[code].teaches[topic])
            for code, grade in sorted(profile.completed_courses.items())
            if code in self.kg.courses and self.kg.courses[code].teaches.get(topic, 0) >= 0.5
        ]
        grades = [(grade, depth) for grade, depth in completions if grade is not None]
        prior = kt.combine_grades(grades) if grades else None
        state = kt.init_skill(topic, self.calib, profile, course_grade=prior)
        # A passed course still needs a check (T3). Its grade can be unknown.
        state.module_completed = bool(completions)
        state.course_credited = bool(grades)
        if topic in profile.prior_diagnostic:  # a seed profile's earlier diagnostic: a calibration prior
            state = diagnostic.apply_prior(state, profile.prior_diagnostic[topic], self.calib)
        if diagnostic.proves(profile.diagnostic_strong.get(topic)):
            # a strong-source diagnostic at the live proof bar is a real check: the topic starts proven. Course grades
            # and self-claims never get here. CoreLoop carries this host proof (cl_carry) once it first asks.
            state = state.model_copy(update={"proficiency_demonstrated": True,
                                             "proof_source": diagnostic.DIAGNOSTIC_PROOF})
        return state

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
            self._sync_cgpa(student_id)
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

    def _sync_cgpa(self, student_id: str) -> None:
        """After a record write, the stored CGPA follows the record, so eligibility and the plan see the new grade.
        Part of the caller's transaction: nothing is committed here."""
        cpi = record_cpi(self.latest_academic_record(student_id))
        if cpi is None:
            return
        raw = self.db.execute("SELECT profile_json FROM students WHERE student_id=?", (student_id,)).fetchone()
        stored = StudentProfile.model_validate_json(raw[0]).model_copy(update={"cgpa": cpi, "cgpa_known": True})
        self.db.execute("UPDATE students SET profile_json=? WHERE student_id=?",
                        (stored.model_dump_json(exclude={"credits_done_by_term"}), student_id))

    def _course_grade_pairs(self, profile: StudentProfile) -> dict[str, list[tuple[float, float]]]:
        pairs: dict[str, list[tuple[float, float]]] = {}
        for code, grade in sorted(profile.completed_courses.items()):
            course = self.kg.courses.get(code)
            if course and grade is not None:
                for skill, weight in course.teaches.items():
                    if weight >= 0.5:
                        pairs.setdefault(skill, []).append((grade, weight))
        return pairs

    def priors(self, profile: StudentProfile) -> dict[str, SkillKTState]:
        return {topic: self.topic_prior(profile, topic) for topic in sorted(self.kg.micro)}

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
        return self.project_states(self.states(student_id))

    def project_states(self, raw: dict[str, SkillKTState]) -> dict[str, SkillKTState]:
        return {k: diagnostic.project(v, self.now_days, self.calib) for k, v in raw.items()}

    def state(self, student_id: str, skill_id: str) -> SkillKTState:
        return self.states(student_id)[skill_id]

    @staticmethod
    def _apply(state: SkillKTState, e: EvidenceEvent, calib: Calibration) -> SkillKTState:
        if e.calibration_check:
            return diagnostic.apply(state, e, calib)
        y, w, completion = normalize_signal(e)
        if completion:
            return kt.mark_completed(state, e.timestamp_days)
        if state.check_belief is not None:
            state = state.model_copy(update={"check_belief": None})
        if e.assessment_edit is not None:
            updated = kt.update_skill(state, y, w, None, e.timestamp_days, calib)
            # A reported result informs planning without changing the proof state.
            return updated.model_copy(update={name: getattr(state, name) for name in (
                "elo_theta", "elo_var", "passed_items", "proof_checks", "proof_latest_pass",
                "proof_timestamp_days", "proficiency_demonstrated", "next_review_day", "review_k",
            )})
        if e.signal_type == "board_practice":  # X5: light practice only; see kt_engine.practice_nudge
            return kt.practice_nudge(state, w)
        if e.proof is None:
            return kt.update_skill(state, y, w, e.item_id, e.timestamp_days, calib)
        return kt.update_skill(state, y, w, e.item_id, e.timestamp_days, calib, proof=e.proof)

    # ---- events ----

    def prepare_event(self, event: EvidenceEvent, pending: list[EvidenceEvent]) -> EvidenceEvent:
        """Attach store-specific evidence metadata before planning from pending events."""
        return event

    def append_event(self, e: EvidenceEvent, *, commit: bool = True) -> tuple[EvidenceEvent, SkillKTState, SkillKTState]:
        """Log the event (the store assigns its id) and update the cached state. Returns (event, prev, new)."""
        if e.node_id not in self.kg.micro:
            raise ValueError(f"unknown micro-topic {e.node_id}")
        nxt = self.db.execute("SELECT COALESCE(MAX(event_id), 0) + 1 FROM evidence_log").fetchone()[0]
        e = e.model_copy(update={"event_id": nxt})
        self.db.execute("INSERT INTO evidence_log VALUES (?, ?, ?)", (nxt, e.student_id, e.model_dump_json()))
        prev = self.state(e.student_id, e.node_id)
        new = self._apply(prev, e, self.calib)
        daily_review.record(self.db, e, prev, new)
        self._write_states(e.student_id, {e.node_id: new})
        if commit:
            self._commit()
        return e, prev, new

    def events(self, student_id: str) -> list[EvidenceEvent]:
        rows = self.db.execute(
            "SELECT payload_json FROM evidence_log WHERE student_id=? ORDER BY event_id", (student_id,)
        )
        events = [EvidenceEvent.model_validate_json(r[0]) for r in rows]
        return [e for e in events if not e.withdrawn]

    def replayed_states(self, profile: StudentProfile, *, events: list[EvidenceEvent] | None = None,
                        log_reviews: bool = False) -> dict[str, SkillKTState]:
        """Compute beliefs for a proposed profile using its existing event log."""
        states = self.priors(profile)
        if log_reviews:
            daily_review.clear(self.db, profile.student_id)
        for e in self.events(profile.student_id) if events is None else events:
            prev = states[e.node_id]
            states[e.node_id] = self._apply(prev, e, self.calib)
            if log_reviews:
                daily_review.record(self.db, e, prev, states[e.node_id])
        return states

    def withdraw_assessment(self, student_id: str, evidence: list[EvidenceEvent]) -> None:
        self.db.executemany("UPDATE evidence_log SET payload_json=? WHERE student_id=? AND event_id=?", [
            (e.model_copy(update={"withdrawn": True}).model_dump_json(), student_id, e.event_id) for e in evidence
        ])

    def plan_at(self, student_id: str, version: int) -> dict | None:
        row = self.db.execute("SELECT plan_json FROM plan_versions WHERE student_id=? AND version=?",
                              (student_id, version)).fetchone()
        return json.loads(row[0]) if row else None

    def replay(self, student_id: str, *, commit: bool = True) -> dict[str, SkillKTState]:
        """Rebuild a student's state from priors and the log, in event order."""
        states = self.replayed_states(self.profile(student_id), log_reviews=True)
        self.save_replayed_states(student_id, states, commit=commit)
        return states

    def save_replayed_states(self, student_id: str, states: dict[str, SkillKTState], *, commit: bool = True) -> None:
        self._write_states(student_id, states)
        if commit:
            self._commit()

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
            self._commit()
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
