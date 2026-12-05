"""Catalogue reads and the resource-event log. MemoryStore/MemoryCatalogue run everywhere; the Postgres tests skip
when no database is reachable (URL: CORE_LOOP_TEST_DB, else DATABASE_URL, else the local dev database on 5434).
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest

psycopg = pytest.importorskip("psycopg")

from experiments.core_loop_final.catalogue import MemoryCatalogue, PgCatalogue, prerequisites  # noqa: E402
from experiments.core_loop_final.resources import Resource, ResourceEvent  # noqa: E402
from experiments.core_loop_final.store import MemoryStore, PgStore, connect  # noqa: E402

URL = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


def _res(rid, skill, source="external", role="teach", weight=0.5):
    return Resource(resource_id=rid, skill_id=skill, title=rid, url=None if source == "institute" else f"https://x/{rid}",
                    source=source, role=role, weight=weight, minutes=None)


def _ev(eid, learner="A", skill="s", at=T0, action="shown", resource="r1"):
    return ResourceEvent(event_id=eid, learner_id=learner, skill_id=skill, resource_id=resource,
                         trigger="primer", action=action, at=at)


# ---------------------------------------------------------------- MemoryCatalogue
def test_memory_catalogue_groups_by_skill_and_keeps_empty_keys():
    cat = MemoryCatalogue([_res("a", "s1", "institute", "note"), _res("b", "s1"), _res("c", "s2", role="video")])
    out = cat.for_skills(["s1", "s2", "s3"])
    assert [r.resource_id for r in out["s1"]] == ["a", "b"]
    assert [r.resource_id for r in out["s2"]] == ["c"]
    assert out["s3"] == []


def test_memory_catalogue_returns_copies():
    cat = MemoryCatalogue([_res("a", "s1")])
    cat.for_skills(["s1"])["s1"].clear()
    assert len(cat.for_skills(["s1"])["s1"]) == 1


# ---------------------------------------------------------------- event log on MemoryStore
def test_memory_event_log_is_idempotent_on_event_id():
    s = MemoryStore()
    assert s.log_resource_event(_ev("e1")) is True
    assert s.log_resource_event(_ev("e1", action="opened")) is False  # retry: first write wins
    assert [e.action for e in s.resource_events("A")] == ["shown"]


def test_memory_event_log_filters_and_orders():
    s = MemoryStore()
    s.log_resource_event(_ev("e2", at=T0 + timedelta(minutes=5), skill="s"))
    s.log_resource_event(_ev("e1", at=T0 + timedelta(minutes=5), skill="s"))
    s.log_resource_event(_ev("e0", at=T0, skill="t"))
    s.log_resource_event(_ev("x", learner="B", at=T0))
    assert [e.event_id for e in s.resource_events("A")] == ["e0", "e1", "e2"]
    assert [e.event_id for e in s.resource_events("A", ["t"])] == ["e0"]
    assert s.resource_events("A", []) == []
    assert [e.event_id for e in s.resource_events("B")] == ["x"]


# ---------------------------------------------------------------- Postgres
@pytest.fixture
def store():
    try:
        conn = connect(URL)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {URL.split('@')[-1]}: {exc}")
    schema = f"cattest_{uuid.uuid4().hex[:10]}"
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


def test_pg_event_log_round_trip_and_idempotency(store):
    assert store.log_resource_event(_ev("p1", at=T0)) is True
    assert store.log_resource_event(_ev("p1", at=T0, action="completed")) is False
    store.log_resource_event(_ev("p2", at=T0 + timedelta(minutes=1), skill="t"))
    store.conn.commit()
    got = store.resource_events("A")
    assert [e.event_id for e in got] == ["p1", "p2"]
    assert got[0] == _ev("p1", at=T0)
    assert [e.event_id for e in store.resource_events("A", ["t"])] == ["p2"]
    assert store.resource_events("A", []) == []


def test_pg_event_log_rejects_unknown_action(store):
    with pytest.raises(psycopg.errors.CheckViolation):
        store.log_resource_event(_ev("bad", action="clicked"))
    store.conn.rollback()


@pytest.fixture
def kg_conn():
    """Plain tuple-row connection to the public schema, where the kg_* tables live (read-only use)."""
    try:
        c = psycopg.connect(URL, connect_timeout=5)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {URL.split('@')[-1]}: {exc}")
    try:
        c.execute("SELECT 1 FROM kg_skill_material LIMIT 0")
    except psycopg.errors.UndefinedTable:
        c.rollback()
        c.close()
        pytest.skip("kg_* tables not present in this database")
    yield c
    c.rollback()
    c.close()


def _skill_with_note_and_external(conn):
    row = conn.execute(
        "SELECT skill FROM kg_skill_material WHERE type = 'covers' GROUP BY skill HAVING"
        " bool_or(item IN (SELECT id FROM kg_notes)) AND"
        " bool_or(item IN (SELECT id FROM kg_resources WHERE url IS NOT NULL))"
        " ORDER BY skill LIMIT 1").fetchone()
    conn.rollback()
    return row[0] if row else None


def test_pg_catalogue_reads_notes_and_external_resources(kg_conn):
    skill = _skill_with_note_and_external(kg_conn)
    if skill is None:
        pytest.skip("no skill with both a note and an external resource")
    out = PgCatalogue(kg_conn).for_skills([skill, "no_such_skill_xyz"])
    kg_conn.rollback()
    rs = out[skill]
    sources = {r.source for r in rs}
    assert {"institute", "external"} <= sources
    assert all(0.0 <= r.weight <= 1.0 for r in rs)
    assert all(r.skill_id == skill for r in rs)
    for r in rs:
        if r.source == "institute":
            assert r.role == "note" and r.url is None and r.minutes is None
        else:
            assert r.url and r.role in {"teach", "video", "practice", "discussion", "platform"}
    assert out["no_such_skill_xyz"] == []


def test_pg_catalogue_is_deterministic(kg_conn):
    skill = _skill_with_note_and_external(kg_conn)
    if skill is None:
        pytest.skip("no skill with both a note and an external resource")
    cat = PgCatalogue(kg_conn)
    first = cat.for_skills([skill])[skill]
    kg_conn.rollback()
    assert first == cat.for_skills([skill])[skill]
    kg_conn.rollback()


def test_pg_prerequisites_read_requires_edges(kg_conn):
    row = kg_conn.execute("SELECT src, dst FROM kg_edges WHERE type = 'requires' ORDER BY src, dst LIMIT 1").fetchone()
    kg_conn.rollback()
    if row is None:
        pytest.skip("no requires edges")
    reqs = prerequisites(kg_conn, row[0])
    kg_conn.rollback()
    assert row[1] in reqs
    assert prerequisites(kg_conn, "no_such_skill_xyz") == []
    kg_conn.rollback()
