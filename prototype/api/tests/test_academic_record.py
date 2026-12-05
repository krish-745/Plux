from uuid import uuid4

import psycopg
import pytest
from psycopg import sql

from experiments.prototype_1_3 import kt_variants, macro, micro, settings
from experiments.prototype_1_3.academic_record import AcademicRecordEntry
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.tests.test_grade_not_mastery import SKILL, add_student, record_result
from prototype.api import flags
from prototype.api.engine import P1Store
from prototype.api.tests.conftest import TEST_URL, _db_up


@pytest.fixture(params=["file", "postgres"])
def store(request, tmp_path, monkeypatch):
    seed, _ = mock_seed()
    kg, calib = KnowledgeGraph(seed), Calibration()
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d017"]))
    with kt_variants.installed(kt_variants.VARIANTS["V7_floor_decay"]):
        if request.param == "file":
            repository = Store(kg, calib, tmp_path / "record.sqlite")
            try:
                yield repository
            finally:
                repository.db.close()
        else:
            assert _db_up(), f"Postgres test database is required at {TEST_URL.rsplit('@', 1)[-1]}"
            schema = f"record_test_{uuid4().hex}"
            monkeypatch.setenv("DATABASE_URL", TEST_URL)
            with psycopg.connect(TEST_URL, autocommit=True) as conn:
                conn.execute(flags.SCHEMA)
                repository = P1Store(kg, calib, dsn=TEST_URL, schema=schema)
                try:
                    yield repository
                finally:
                    repository.db.close()
                    conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def entry(term=1, course_code="CS101", **changes):
    fields = {
        "term": term, "course_code": course_code, "credits": 4,
        "grade_scale": 10, "grade": 8, "result": "passed", "source": "student",
    }
    return AcademicRecordEntry(**(fields | changes))


def profile(store, sid="record-student", **changes):
    fields = {
        "student_id": sid, "programme": "Computer Science", "year": 3,
        "cgpa": 8.0, "goal_id": "GOAL_SWE", "current_semester": 5,
    }
    store.add_student(StudentProfile(**(fields | changes)))
    store.db.commit()
    return sid


def test_edits_append_and_keep_each_revisions_source(store):
    sid = profile(store)
    other = profile(store, "another-student")
    original = store.add_academic_record(sid, entry(source="transcript"))
    corrected = store.edit_academic_record(sid, entry(grade=9, source="admin"), expected_revision=1)
    student = store.add_academic_record(sid, entry(2, "MA204"))

    assert [row.revision for row in (original, corrected, student)] == [1, 2, 1]
    assert store.latest_academic_record(sid) == [corrected, student]
    assert store.academic_record_history(sid, 1, "CS101") == [original, corrected]
    assert [row.source for row in (original, corrected, student)] == ["transcript", "admin", "student"]
    assert [row.grade for row in (original, corrected)] == [8, 9]
    assert store.latest_academic_record(other) == []
    with pytest.raises(ValueError, match="already exists"):
        store.add_academic_record(sid, entry())
    with pytest.raises(ValueError, match="revision"):
        store.edit_academic_record(sid, entry(grade=7), expected_revision=1)
    assert store.academic_record_history(sid, 1, "CS101") == [original, corrected]


def test_three_terms_project_credits_and_clear_prerequisite(store):
    sid = profile(store)
    course = store.kg.courses["CS302"]
    course.semester = store.kg.courses["CS101"].semester = 5
    before = store.profile(sid)
    assert before.credits_left(24) == 24
    assert "needs CS101" in macro.blocked(course.code, before, store.kg)

    failed = store.add_academic_record(sid, entry(grade=2, result="failed", backlog=True))
    assert failed.backlog
    assert "CS101" not in store.profile(sid).completed_courses
    assert store.profile(sid).credits_done_by_term == {1: 0}
    passed = store.add_academic_record(sid, entry(2, grade=72, grade_scale=100, repeat=True))
    assert passed.repeat
    store.add_academic_record(sid, entry(1, "MA204", credits=3.5, grade=2.8, grade_scale=4))
    store.add_academic_record(sid, entry(3, "MA201", credits=3, grade=7))
    after = store.profile(sid)

    assert after.completed_courses == pytest.approx({"CS101": 0.72, "MA204": 0.7, "MA201": 0.7})
    assert after.credits_done_by_term == {1: 3.5, 2: 4, 3: 3}
    assert after.credits_left(24) == 13.5
    assert macro.blocked(course.code, after, store.kg) is None

    # A later repeat can update the grade without awarding the same course credit twice.
    store.add_academic_record(sid, entry(3, grade=9, repeat=True))
    repeated = store.profile(sid)
    assert repeated.completed_courses["CS101"] == pytest.approx(0.9)
    assert repeated.credits_done_by_term == after.credits_done_by_term


def test_explicit_results_override_only_the_matching_legacy_courses(store):
    sid = profile(store, completed_courses={"CS101": 0.8, "MA204": 0.9})
    assert store.profile(sid).completed_courses == {"CS101": 0.8, "MA204": 0.9}
    store.add_academic_record(sid, entry(grade=2, result="failed"))
    assert store.profile(sid).completed_courses == {"MA204": 0.9}
    store.edit_academic_record(sid, entry(grade=7), expected_revision=1)
    store.update_profile(store.profile(sid).model_copy(update={"weekly_hours_available": 15}))
    assert store.profile(sid).completed_courses == {"CS101": 0.7, "MA204": 0.9}
    (stored_json,) = store.db.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
    stored = StudentProfile.model_validate_json(stored_json)
    assert stored.completed_courses == {"MA204": 0.9}
    assert stored.weekly_hours_available == 15


def test_record_grade_changes_prior_and_lesson_time_without_proof(store):
    sid = add_student(store, 0.6).student_id
    store.db.commit()
    course = store.kg.courses["CS201"]
    course.semester = 3
    course.teaches = {"micro_sets_logic": 1.0}

    def lesson():
        p = store.profile(sid)
        states = store.planning_states(sid)
        skill = states[SKILL]
        goal = store.kg.goals[p.goal_id]
        assert skill.course_credited and skill.module_completed
        assert skill.assessments_taken == 0 and skill.passed_items == [] and skill.elo_theta == 0
        assert not skill.proficiency_demonstrated and not skill.routine_unlocked
        assert SKILL in macro.unmet_targets(goal, states, p)
        week = micro.build_week(p, goal, store.kg, states, {}, current_courses=[course.code])
        block = next(b for b in week["blocks"] if b["micro"] == "micro_sets_logic")
        assert block["reason"] == "COURSE_PATH"
        return skill.predicted_mean, sum(item["minutes"] for item in block["items"])

    store.add_academic_record(sid, entry(grade=6))
    low_prior, low_minutes = lesson()
    store.edit_academic_record(sid, entry(grade=10), expected_revision=1)
    high_prior, high_minutes = lesson()
    assert high_prior > low_prior
    assert high_minutes < low_minutes
    assert store.events(sid) == []
    p = store.profile(sid)
    intro = micro.build_week(p, store.kg.goals[p.goal_id], store.kg, store.planning_states(sid), {})
    assert any(b["micro"] == SKILL and b["reason"] == "BRIDGE_VERIFY" for b in intro["blocks"])


def test_record_write_and_replay_roll_back_together(store, monkeypatch):
    sid = profile(store)
    original = store.add_academic_record(sid, entry())
    record_result(store, store.profile(sid), "diagnostic_quiz", item="existing-assessment")
    before = store.state(sid, SKILL)
    write_states = store._write_states

    def fail_after_writing_states(student_id, states):
        write_states(student_id, states)
        raise RuntimeError("replay interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(store, "_write_states", fail_after_writing_states)
        with pytest.raises(RuntimeError, match="replay interrupted"):
            store.edit_academic_record(sid, entry(grade=10), expected_revision=1)
    assert store.academic_record_history(sid, 1, "CS101") == [original]
    assert store.state(sid, SKILL) == before

    later = store.edit_academic_record(sid, entry(grade=10), expected_revision=1)
    assert later.revision == 2
    assert store.state(sid, SKILL).assessments_taken == before.assessments_taken == 1
    assert not store.state(sid, SKILL).proficiency_demonstrated


@pytest.mark.parametrize("store", ["postgres"], indirect=True)
def test_postgres_migrates_an_existing_engine_schema_without_reset(store):
    sid = profile(store, completed_courses={"CS101": 0.8})
    store.db.executescript("DROP VIEW academic_record_current; DROP TABLE academic_record_pending, academic_record;")
    store.db.commit()
    reopened = P1Store(store.kg, store.calib, dsn=TEST_URL, schema=store.db.schema)
    try:
        assert reopened.profile(sid).completed_courses == {"CS101": 0.8}
        assert reopened.latest_academic_record(sid) == []
        row = reopened.add_academic_record(sid, entry(grade=9))
        later = P1Store(store.kg, store.calib, dsn=TEST_URL, schema=store.db.schema)
        try:
            assert later.latest_academic_record(sid) == [row]
            assert later.profile(sid).completed_courses == {"CS101": 0.9}
        finally:
            later.db.close()
    finally:
        reopened.db.close()


def test_record_cpi_is_credit_weighted_with_the_better_repeat_grade_and_f_as_zero():
    from experiments.prototype_1_3.academic_record import AcademicRecordRow, record_cpi

    def row(term, code, credits, grade, result="passed"):
        return AcademicRecordRow(student_id="s", revision=1, term=term, course_code=code, credits=credits,
                                 grade_scale=10, grade=grade, result=result, source="admin")

    assert record_cpi([]) is None and record_cpi([row(1, "A", 0, 9)]) is None
    assert record_cpi([row(1, "A", 4, 8), row(1, "B", 2, 5)]) == round((4 * 8 + 2 * 5) / 6, 2)
    # a repeat counts once at the better grade (R066); a course never passed counts as F (R064)
    assert record_cpi([row(1, "A", 4, 4), row(3, "A", 4, 9), row(2, "B", 2, 6, "failed")]) == round(4 * 9 / 6, 2)
