"""The same loop on real Postgres: schema, locking, idempotency, versions, nightly. Each test gets its own schema.
Skips when no Postgres is reachable (as the base's prototype/api tests do). URL: CORE_LOOP_TEST_DB, else
DATABASE_URL, else the local dev database on port 5434.
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest

psycopg = pytest.importorskip("psycopg")

from experiments.core_loop_final import nightly  # noqa: E402
from experiments.core_loop_final.core import AnswerEvent, Item  # noqa: E402
from experiments.core_loop_final.engine import CoreLoop  # noqa: E402
from experiments.core_loop_final.store import PgStore, connect  # noqa: E402

URL = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


@pytest.fixture
def store():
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


def bank():
    out = [Item(f"p{i}", "s", f"f{i % 4}", "mcq" if i % 2 else "numeric", 4 if i % 2 else None, 1 + i % 10)
           for i in range(16)]
    return out + [Item(f"h{i}", "s", f"hf{i}", "numeric", None, 5, "holdout") for i in range(6)]


def run_to_proven(loop, at):
    n = 0
    while loop.state("A", "s", at)["status"] != "proven":
        d = loop.next_question("A", "s", at)
        loop.record_answer(AnswerEvent(f"e{n}", "A", "s", d.item_id, at, d.mode, True, True, active_ms=20000))
        n += 1
        at += timedelta(minutes=2)
        assert n < 50
    return at, n


def test_migrate_twice_and_default_versions(store):
    store.migrate()
    loop = CoreLoop(store)
    assert loop.v.item_version == 1 and loop.v.fsrs_version == 1 and len(loop.v.fsrs_weights) == 34


def test_an_old_log_with_lkt_columns_accepts_irt_only_rows(store):
    """A database made before the IRT-only engine has NOT NULL LKT columns; migrate keeps them but drops NOT NULL."""
    store.migrate()
    store.conn.execute("ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS p_lkt double precision NOT NULL")
    store.conn.execute("ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS lkt_version integer NOT NULL")
    store.migrate()
    rows = store.conn.execute("SELECT column_name, is_nullable FROM information_schema.columns WHERE table_name ="
                              " 'cl_answer_log' AND column_name IN ('p_lkt', 'lkt_version')"
                              " AND table_schema = current_schema()").fetchall()
    assert sorted((r["column_name"], r["is_nullable"]) for r in rows) == [("lkt_version", "YES"), ("p_lkt", "YES")]


def test_old_fsrs6_weights_are_replaced_by_fsrs7_on_migrate(store):
    from experiments.core_loop_final.fsrs7 import DEFAULT_WEIGHTS

    store.migrate()
    store.conn.execute("UPDATE cl_fsrs_params SET active=false WHERE active")
    store.conn.execute("INSERT INTO cl_fsrs_params (active, weights) VALUES (true, %s)", ([0.5] * 21,))
    store.migrate()
    v = CoreLoop(store).v
    assert v.fsrs_weights == DEFAULT_WEIGHTS and v.fsrs_version > 1  # a new version; the FSRS-6 row stays as history


def test_register_is_upsert(store):
    loop = CoreLoop(store)
    assert loop.register_items(bank()) == 22
    assert loop.register_items(bank()) == 0
    assert len(store.items_for_skill("s")) == 22


def test_full_lifecycle_persists(store):
    loop = CoreLoop(store)
    loop.register_items(bank())
    at, n = run_to_proven(loop, T0)
    store.conn.commit()
    fresh = CoreLoop(store)  # new instance reads only from the database
    v = fresh.state("A", "s", at)
    assert v["status"] == "proven" and v["retention"] == "retained" and v["review_due_at"]
    rows = store.conn.execute("SELECT count(*) AS n, bool_or(certified) AS c FROM cl_answer_log").fetchone()
    assert rows["n"] == n and rows["c"]
    due = datetime.fromisoformat(v["review_due_at"]) + timedelta(days=1)  # reviews are checked at the start of a day
    assert fresh.due_reviews("A", due)[0]["skill_id"] == "s"
    assert store.conn.execute("SELECT review_due_at FROM cl_skill_state").fetchone()["review_due_at"] is not None


def test_duplicate_event_is_ignored(store):
    loop = CoreLoop(store)
    loop.register_items(bank())
    d = loop.next_question("A", "s", T0)
    e = AnswerEvent("dup", "A", "s", d.item_id, T0, d.mode, True, True)
    loop.record_answer(e)
    assert loop.record_answer(e)["duplicate"]
    assert store.conn.execute("SELECT count(*) AS n FROM cl_answer_log").fetchone()["n"] == 1
    assert store.conn.execute("SELECT n FROM cl_learner").fetchone()["n"] == 1


def test_unknown_item_rolls_back(store):
    loop = CoreLoop(store)
    loop.register_items(bank())
    with pytest.raises(KeyError):
        loop.record_answer(AnswerEvent("x", "A", "s", "nope", T0, "practice", True, True))
    assert store.conn.execute("SELECT count(*) AS n FROM cl_answer_log").fetchone()["n"] == 0


def test_nightly_adopts_new_item_version_and_pins(store):
    loop = CoreLoop(store)
    loop.register_items(bank())
    at, n = T0, 0
    for L in range(14):
        for k in range(10):
            d = loop.next_question(f"L{L}", "s", at)
            if d.item_id is None:
                break
            y = (L + k) % 3 != 0
            loop.record_answer(AnswerEvent(f"n{n}", f"L{L}", "s", d.item_id, at, d.mode, y, y))
            n += 1
    out = nightly.run_all(store, at + timedelta(days=1))
    store.conn.commit()
    assert out["calibrate_items"]["action"] == "adopted"
    assert out["refit_fsrs"]["action"] == "skipped" and set(out) == {"calibrate_items", "refit_fsrs"}
    assert loop.v.item_version == 1  # a running instance keeps its pinned version
    newer = CoreLoop(store)
    assert newer.v.item_version == 2 and any(p.n > 0 for p in newer.v.items.values())
    jobs = store.conn.execute("SELECT job FROM cl_job_run ORDER BY id").fetchall()
    assert [j["job"] for j in jobs] == ["calibrate_items", "refit_fsrs"]
    again = nightly.run_all(store, at + timedelta(days=1))
    assert again["calibrate_items"]["action"] in ("skipped", "adopted")


def test_nightly_batch_runs_once_per_night_on_postgres(store):
    from datetime import UTC, datetime, timedelta
    store.migrate()
    CoreLoop(store)
    at = datetime(2026, 12, 7, 21, 35, tzinfo=UTC)  # 03:05 India time
    assert nightly.run_if_due(store, at)["action"] == "ran"
    assert nightly.run_if_due(store, at + timedelta(hours=1))["action"] == "skipped"
    assert store.try_lock(nightly.LOCK)  # the lock was released after the run
    store.unlock(nightly.LOCK)
