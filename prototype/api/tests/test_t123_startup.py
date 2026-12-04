"""T123 repairs update serving rows in place on Postgres startup."""

import json

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from prototype.api import db
from prototype.api.tests.conftest import BASE, TEST_DB

REPAIRS = json.loads((db.ROOT / "kg/gates/pyq_repairs_t123.json").read_text(encoding="utf-8"))


@pytest.fixture
def bank_db(monkeypatch):
    name = f"{TEST_DB}_t123"
    dsn = make_conninfo(BASE, dbname=name)
    try:
        admin = psycopg.connect(BASE, autocommit=True, connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    with admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        monkeypatch.setenv("DATABASE_URL", dsn)
        try:
            yield dsn
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def snapshot(dsn):
    with psycopg.connect(dsn) as conn:
        rows = {item: (q, a, g, versions) for item, q, a, g, versions in conn.execute(
            """SELECT q.id, to_jsonb(q), to_jsonb(a), to_jsonb(g),
                      ARRAY[q.xmin::text, a.xmin::text, g.xmin::text]
               FROM kg_questions q LEFT JOIN kg_answers a ON a.question_id = q.id
               LEFT JOIN kg_answer_grading g ON g.question_id = q.id"""
        )}
        releases = conn.execute("SELECT version, sha, loaded_at FROM bank_releases ORDER BY version").fetchall()
    return rows, releases


def serving(row):
    question, answer, grading, _ = row
    return {k: v for k, v in question.items() if k != "bank_version"}, answer, grading


def test_t123_startup_matches_v43_and_is_idempotent(bank_db):
    db.ensure_ready()
    fresh, receipts = snapshot(bank_db)
    assert receipts[-1][0] >= 43
    assert db.ensure_ready() == {}
    assert snapshot(bank_db) == (fresh, receipts)

    # Rewind the 31 rows using their recorded preimages. The independently
    # loaded historical seed is exercised by the release verification.
    with psycopg.connect(bank_db) as conn:
        for item, evidence in REPAIRS.items():
            if evidence["kind"] == "context_review":
                conn.execute("UPDATE kg_questions SET needs_figure = true, bank_version = 41 WHERE id = %s", (item,))
                continue
            before = evidence["before"]
            conn.execute("UPDATE kg_questions SET format = %s, bank_version = 41 WHERE id = %s",
                         (before["format"], item))
            conn.execute("UPDATE kg_answers SET answer = %s, options = %s WHERE question_id = %s",
                         (before["answer"], before["options"], item))
            if before["format"] != evidence["after"]["format"]:
                conn.execute("INSERT INTO kg_answer_grading (question_id, tolerance, checked_by) "
                             "VALUES (%s, 0.1, 'obsolete-metadata')", (item,))

    old, receipts = snapshot(bank_db)
    assert len(REPAIRS) == 31
    assert all(serving(old[item]) != serving(fresh[item]) for item in REPAIRS)
    db.ensure_ready()
    repaired, after_receipts = snapshot(bank_db)
    assert after_receipts == receipts
    assert repaired.keys() == old.keys()
    for item, row in repaired.items():
        if item in REPAIRS:
            assert serving(row) == serving(fresh[item]), item
            assert row[0]["bank_version"] == 41
        else:
            assert row == old[item], item
    assert db.ensure_ready() == {}
    assert snapshot(bank_db) == (repaired, receipts)


def test_v51_startup_adds_missing_questions_and_preserves_admin_key(bank_db):
    from kg import release

    version, manifest_path = release.latest()
    if version != 51:
        pytest.skip("v51 is no longer the packaged release")
    current = json.loads(manifest_path.read_text(encoding="utf-8"))
    previous = json.loads((release.OUT / "bank_v37.json").read_text(encoding="utf-8"))
    additions = sorted(current["bands"].keys() - previous["bands"].keys())
    db.ensure_ready()
    fresh, _ = snapshot(bank_db)
    with psycopg.connect(bank_db) as conn:
        conn.execute("SELECT set_config('funda.api_edit', 'on', true)")
        conn.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (additions,))
        conn.execute("UPDATE kg_questions SET bank_version = 37 WHERE bank_version = 51")
        conn.execute("DELETE FROM bank_releases WHERE version = 51")
        db._load_pg().record_bank_release(conn, 37, previous)
        edited = conn.execute(
            """SELECT q.id FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
               WHERE q.source = 'generated' AND q.bank_version = 37 ORDER BY q.id LIMIT 1"""
        ).fetchone()[0]
        conn.execute("UPDATE kg_answers SET answer = 'existing admin edit' WHERE question_id = %s", (edited,))

    counts = db.ensure_ready()
    assert sum(rows.get("kg_questions", 0) for rows in counts.values()) == len(additions)
    upgraded, receipts = snapshot(bank_db)
    assert receipts[-1][:2] == (version, current["bank_sha"])
    assert upgraded.keys() == fresh.keys()
    assert all(upgraded[item][:3] == fresh[item][:3] for item in additions)
    assert upgraded[edited][1]["answer"] == "existing admin edit"
    assert all(upgraded[item][0]["bank_version"] == version for item in current["bands"])
    assert db.ensure_ready() == {}
    assert snapshot(bank_db) == (upgraded, receipts)
