"""Compare the D019 replay's held-topic offer and hint reads with real Postgres."""

import json
import threading
from contextlib import closing
from itertools import islice
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit
from unittest.mock import patch

import psycopg
import pytest
import yaml
from psycopg import sql
from psycopg.types.json import Jsonb

from evals.learning_loop.__main__ import _fixtures
from evals.learning_loop.adapters import ReplayWorld, offline_world
from evals.learning_loop.proof import _exposures, _inventory
from evals.learning_loop.receipt import V37_RELEASE_SHA
from evals.metamorphic import run as meta
from evals.tests.test_learning_loop import loop_release  # noqa: F401
from experiments.prototype_1_3 import kt_variants, settings
from prototype.api import db, engine, kg_read, onboarding, programmes, retrieve

ADMIN_URL = "postgresql://funda:funda@127.0.0.1:5443/funda"
DB_NAME = "funda_test_evals_t142p2"
PANEL_PROFILES = {"S026", "C001"}
EXPECTED_PROOF = {
    "fresh": (True, True, True), "hint": (True, False, False),
    "reveal": (False, False, False), "shown": (False, False, False),
}


@pytest.fixture
def pg_v37(monkeypatch, tmp_path, loop_release):
    assert loop_release.sha256 == V37_RELEASE_SHA, "the packaged manifest is not the pinned v37"
    target_url = urlunsplit(urlsplit(ADMIN_URL)._replace(path=f"/{DB_NAME}"))
    for name, value in {
        "P1_TEST_DB_ADMIN": ADMIN_URL, "P1_TEST_DB": DB_NAME, "DATABASE_URL": target_url,
        "P1_DATA_DIR": str(tmp_path), "LLM_FAKE": "1", "FUNDA_TRACING": "off",
        "GENERATE_QUESTION": "off", "ENGINE2_SHADOW": "0", "EMBEDDING_MODEL": "",
    }.items():
        monkeypatch.setenv(name, value)
    local = threading.local()
    monkeypatch.setattr(db, "_local", local)
    monkeypatch.setattr(kg_read, "_ROWS", None)
    name = sql.Identifier(DB_NAME)
    with psycopg.connect(ADMIN_URL, autocommit=True, connect_timeout=5) as admin:
        # A collision fails instead of reusing or dropping a database we did not create.
        admin.execute(sql.SQL("CREATE DATABASE {}").format(name))
        try:
            db.ensure_ready()
            with db.cursor() as cur:
                cur.execute("SELECT version, sha FROM bank_releases ORDER BY version DESC LIMIT 1")
                assert cur.fetchone() == {"version": 37, "sha": loop_release.bank_sha}, "PG loaded the wrong bank"
            kg_read.preload()
            yield local.conn
        finally:
            if hasattr(local, "conn"):
                local.conn.close()
            admin.execute(sql.SQL("DROP DATABASE {}").format(name))


def _held_topics(world, profiles):
    held = set()
    for sid, path in profiles:
        meta._ensure_student_loaded(world, sid, yaml.safe_load(path.read_text(encoding="utf-8")))
        _, plan = world.latest(sid)
        held.update(topic for block in plan["week"]["held"] for topic in block["waiting_on"])
    return held


def _eligible(world, topic):
    _, inventory = _inventory(world, topic)
    return {item for item, row in inventory.items() if not row["rejections"]}


def _sample_topics(world, held):
    # A stable v37 panel from the same two pinned development profiles on every run.
    held_with_quiz = sorted(topic for topic in held if _eligible(world, topic))
    held_empty = sorted(held - set(held_with_quiz))
    other = list(islice((topic for topic in sorted(world.kg.micro.keys() - held) if _eligible(world, topic)), 12))
    assert len(held_with_quiz) >= 8 and len(held_empty) >= 4 and len(other) == 12
    return held_with_quiz[:8] + held_empty[:4] + other


def _offer_checks(world, topic, encode_event):
    eligible = _eligible(world, topic)
    assessed = meta._assessed_items(world, topic)
    if not eligible:
        return assessed, eligible, {}
    item = min(eligible)
    qid = kg_read.question_id(item)
    checks = {}
    for scenario in EXPECTED_PROOF:
        sid = f"synthetic-t142-{topic}-{scenario}"
        with db.cursor() as cur:
            if scenario == "shown":
                cur.execute("INSERT INTO p1_shown (student_id, question_id, day) VALUES (%s,%s,%s)", (sid, qid, 0))
            if scenario in {"hint", "reveal"}:
                # Include both item spellings and (on reveal) both numeric rungs to exercise SQL MAX.
                hints = [{"item": qid, "rung": 1}]
                if scenario == "reveal":
                    hints.append({"item": item, "rung": 3})
                for payload in hints:
                    cur.execute("INSERT INTO p1_events (student_id, kind, data) VALUES (%s,%s,%s)",
                                (sid, "hint_given", encode_event(payload)))
        seen, _ = _exposures(world, sid)
        fresh = {quiz for quiz in eligible if kg_read.question_id(quiz) not in seen}
        proof = world.store._assessment_proof(SimpleNamespace(
            student_id=sid, item_id=item, node_id=topic, timestamp_days=0,
            signal_type="diagnostic_quiz", attempts=1,
        ))
        checks[scenario] = (fresh, (proof.eligible, proof.strong, proof.unseen))
    return assessed, eligible, checks


def test_v37_postgres_held_topic_offer_parity(pg_v37, loop_release):
    fixtures, _ = _fixtures()
    profiles = [(sid, path) for sid, path in fixtures if sid in PANEL_PROFILES]
    assert {sid for sid, _ in profiles} == PANEL_PROFILES
    programmes.install()
    caches = (kg_read.course_names, retrieve.goal_graph, onboarding._items_by_micro)
    for cache in caches:
        cache.cache_clear()
    try:
        with (
            patch.dict(settings.ACTIVE, settings.PRESETS["d019"], clear=True),
            kt_variants.installed(kt_variants.VARIANTS[engine.BELIEF_VARIANT]),
        ):
            pg = ReplayWorld(pg_v37)
            with closing(pg.store.db), patch.object(onboarding, "world", return_value=pg):
                held = _held_topics(pg, profiles)
                topics = _sample_topics(pg, held)
                expected = {topic: _offer_checks(pg, topic, Jsonb) for topic in topics}
        with offline_world(loop_release) as offline:
            offline_held = _held_topics(offline, profiles)
            assert offline_held == held, f"held topics differ: {sorted(held ^ offline_held)}"
            for topic, (assessed, eligible, scenarios) in expected.items():
                actual = _offer_checks(offline, topic, json.dumps)
                assert actual[0] == assessed, f"{topic}: assessed pool differs"
                assert actual[1] == eligible, f"{topic}: proof-eligible pool differs"
                for scenario, (fresh, proof) in scenarios.items():
                    actual_fresh, actual_proof = actual[2][scenario]
                    assert actual_fresh == fresh, f"{topic} ({scenario}): offerable quiz pool differs"
                    assert actual_proof == proof, f"{topic} ({scenario}): proof {actual_proof} != PG {proof}"
                    assert proof == EXPECTED_PROOF[scenario], f"{topic} ({scenario}): unexpected PG proof {proof}"
                    assert (fresh == eligible if scenario == "fresh" else fresh < eligible), (
                        f"{topic} ({scenario}): exposure did not produce the expected offerable pool"
                    )
        print(f"PG/SQLite v37 parity: {len(topics)} topics, {len(held.intersection(topics))} held, "
              f"{sum(len(checks) for _, _, checks in expected.values())} exposure checks")
    finally:
        for cache in caches:
            cache.cache_clear()
