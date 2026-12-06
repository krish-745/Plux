"""Exam timetable and revision target storage, identical on MemoryStore and PgStore.
The Pg cases use a throwaway schema and skip when no Postgres is reachable (same fixture pattern as test_pg.py).
"""

import os
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest

psycopg = pytest.importorskip("psycopg")

from experiments.core_loop_final.store import MemoryStore, PgStore, connect  # noqa: E402

URL = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
T0 = datetime(2026, 12, 10, 9, tzinfo=UTC)
IST = timezone(timedelta(hours=5, minutes=30))


@pytest.fixture
def pg_store():
    try:
        conn = connect(URL)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {URL.split('@')[-1]}: {exc}")
    schema = f"cltest_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}")
    conn.commit()
    s = PgStore(conn)
    s.migrate()
    try:
        yield s
    finally:
        conn.rollback()
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


@pytest.fixture(params=["memory", "pg"])
def store(request):
    if request.param == "memory":
        return MemoryStore()
    return request.getfixturevalue("pg_store")


def exam(eid, course, start, hours=2, tz=None):
    s = start if tz is None else start.astimezone(tz)
    return {"id": eid, "course_id": course, "starts_at": s, "ends_at": s + timedelta(hours=hours)}


def test_round_trip_keeps_datetimes(store):
    exams = [exam("e1", "CS101", T0), exam("e2", "MA201", T0 + timedelta(days=3), tz=IST)]
    saved = store.save_exams("A", exams, T0)
    assert saved == store.load_exams("A")
    assert saved == sorted(exams, key=lambda e: (e["starts_at"], e["id"]))
    assert all(isinstance(e["starts_at"], datetime) and e["starts_at"].tzinfo is not None for e in saved)
    assert all(isinstance(e["ends_at"], datetime) and e["ends_at"].tzinfo is not None for e in saved)


def test_load_sorted_by_start_then_id(store):
    store.save_exams("A", [exam("b", "X", T0 + timedelta(days=1)), exam("c", "Y", T0),
                           exam("a", "Z", T0 + timedelta(days=1))], T0)
    assert [e["id"] for e in store.load_exams("A")] == ["c", "a", "b"]


def test_second_save_replaces_whole_timetable(store):
    store.save_exams("A", [exam("old", "X", T0), exam("keep", "Y", T0 + timedelta(days=1))], T0)
    saved = store.save_exams("A", [exam("keep", "Y", T0 + timedelta(days=2))], T0 + timedelta(hours=1))
    assert [e["id"] for e in saved] == ["keep"]
    assert saved[0]["starts_at"] == T0 + timedelta(days=2)
    assert [e["id"] for e in store.load_exams("A")] == ["keep"]


def test_empty_timetable_and_clearing(store):
    assert store.load_exams("nobody") == []
    store.save_exams("A", [exam("e1", "X", T0)], T0)
    assert store.save_exams("A", [], T0) == []
    assert store.load_exams("A") == []


def test_learners_are_isolated(store):
    store.save_exams("A", [exam("e1", "X", T0)], T0)
    store.save_exams("B", [exam("e2", "Y", T0 + timedelta(days=1))], T0)
    store.save_exams("B", [], T0)
    assert [e["id"] for e in store.load_exams("A")] == ["e1"]
    assert store.load_exams("B") == []


def test_revision_target_upsert_and_default(store):
    assert store.load_revision_target("A") is None
    assert store.save_revision_target("A", "B", T0) is None
    assert store.load_revision_target("A") == "B"
    store.save_revision_target("A", "A", T0 + timedelta(days=1))
    assert store.load_revision_target("A") == "A"
    assert store.load_revision_target("B") is None


def test_pg_rejects_end_not_after_start(pg_store):
    bad = {"id": "e1", "course_id": "X", "starts_at": T0, "ends_at": T0}
    with pytest.raises(psycopg.errors.CheckViolation):
        pg_store.save_exams("A", [bad], T0)


def test_pg_rejects_unknown_target_grade(pg_store):
    with pytest.raises(psycopg.errors.CheckViolation):
        pg_store.save_revision_target("A", "D", T0)
