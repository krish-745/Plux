"""Check the PostgreSQL checkpoint against the engine and its public tables."""
import os
from contextlib import contextmanager

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from evals.learning_loop.bank_comparison import compare_banks
from evals.learning_loop.database import new_world, replay_database, seeded_database
from evals.learning_loop.proof import _fork, compare_prerequisite
from evals.learning_loop.question_wave import generate_wave
from prototype.api import db
from prototype.api.engine2 import store as engine2_store


def test_checkpoint_keeps_saved_state_and_cleans_failed_arm(monkeypatch):
    monkeypatch.setenv("P1_PRESET", "d019")
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    sid = "S026"
    with seeded_database() as seed_dsn:
        with new_world(seed=False) as world:
            day, plan = world.clock(sid), world.latest(sid)
            events = world.store.events(sid)
            with pytest.raises(RuntimeError, match="abandoned arm"):
                with _fork(world) as arm:
                    run_dsn = arm.store.db.dsn
                    with db.cursor() as cur:
                        current = cur.execute("SELECT current_database() AS name").fetchone()["name"]
                    assert current == conninfo_to_dict(run_dsn)["dbname"]
                    assert seed_dsn != run_dsn
                    assert arm.clock(sid) == day
                    assert arm.latest(sid) == plan
                    arm.set_clock(sid, day + 5)
                    raise RuntimeError("abandoned arm")
            assert world.clock(sid) == day
            assert world.latest(sid) == plan

            comparison = compare_prerequisite(world, sid, "graph_terminology", max_answers=1)
            assert comparison["stock"]["initial"] == comparison["candidate"]["initial"]
            assert world.clock(sid) == day
            assert world.latest(sid) == plan
            assert world.store.events(sid) == events

    with psycopg.connect(seed_dsn, dbname="postgres") as admin:
        for dsn in (seed_dsn, run_dsn):
            name = conninfo_to_dict(dsn)["dbname"]
            assert admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone() is None


def test_bank_comparison_runs_the_same_journey_in_each_database(monkeypatch):
    monkeypatch.setenv("P1_PRESET", "d019")
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    sid = "S026"
    report = compare_banks(
        generate_wave(wave="priority"), students=(sid,),
        reference_groups=generate_wave(wave="first"), replay_limit=1,
    )
    scenario, = report["selection"]["selected"]
    results = report["journeys"][sid]
    assert results.keys() == {"shipped", "reference_drafts", "with_drafts"}
    assert all(arm.get("scenario") == scenario for arm in results.values()), results


@pytest.mark.parametrize("name", ["funda", "funda_conv", "funda_t_cxr"])
def test_rejects_non_disposable_templates(name):
    with pytest.raises(ValueError, match="funda_t_cxr_"), replay_database(template_dsn=f"dbname={name}"):
        pytest.fail("opened a non-disposable template")


def test_clone_always_restores_binding_and_drops_run_database(monkeypatch):
    commands = []

    class Admin:
        def execute(self, query):
            commands.append(query.as_string())

    @contextmanager
    def connect(dsn, *, autocommit):
        assert conninfo_to_dict(dsn)["dbname"] == "postgres"
        assert autocommit
        yield Admin()

    monkeypatch.setattr(psycopg, "connect", connect)
    seed = "funda_t_cxr_seed"
    source = f"dbname={seed} options='-c statement_timeout=0'"
    monkeypatch.setenv("DATABASE_URL", source)
    source_connections = db._local
    with pytest.raises(RuntimeError, match="abandoned arm"):
        with replay_database(template_dsn=source) as dsn:
            name = conninfo_to_dict(dsn)["dbname"]
            assert os.environ["DATABASE_URL"] == dsn
            assert os.environ["P1_TEST_DB"] == name
            assert engine2_store.database_url() == dsn
            assert conninfo_to_dict(dsn)["options"] == "-c statement_timeout=0"
            assert db._local is not source_connections
            raise RuntimeError("abandoned arm")

    assert os.environ["DATABASE_URL"] == source
    assert db._local is source_connections
    assert commands == [f'CREATE DATABASE "{name}" TEMPLATE "{seed}"', f'DROP DATABASE "{name}" WITH (FORCE)']
