"""Replay the live submit's shadow worker on the synthetic invariant cohort."""

import hashlib
import json
import random
from dataclasses import asdict
from datetime import UTC
from threading import RLock
from types import SimpleNamespace

from psycopg import sql

from evals.invariants.planner import cohort_paths, load_yaml, to_profile_dict
from evals.students.cohort150 import build_heldout
from experiments.prototype_1_3.schemas import EvidenceEvent, StudentProfile
from prototype.api.engine import P1Store, world
from prototype.api.engine2 import shadow, store
from prototype.api.engine2.config import Config
from prototype.api.engine2.engine import Engine, replay
from prototype.api.engine2.memory import DEFAULT_WEIGHTS
from prototype.api.tests.conftest import client  # noqa: F401

from .conftest import isolated_db


def _cohort():
    dev_paths, _ = cohort_paths()
    dev = [load_yaml(path) for path in dev_paths]
    # The generator also returns hidden truth. Read the visible profile only and leave evals/ untouched.
    heldout = [visible for _, visible, _ in build_heldout().values()]
    assert len(dev) >= 120 and len(heldout) == 30
    profiles = dev + heldout
    assert all(p["synthetic"] for p in profiles)
    assert len({p["id"] for p in profiles}) == len(profiles)
    return sorted(profiles, key=lambda p: p["id"])


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      default=lambda at: at.astimezone(UTC).isoformat())


def _record(conn, profiles, monkeypatch, *, flip=False):
    from prototype.api.main import Answer

    live = world()
    schema = conn.execute("SELECT current_schema()").fetchone()[0]
    live_store = P1Store(live.kg, live.store.calib, schema=schema)
    topic, questions = conn.execute(
        """SELECT e.dst, (array_agg(DISTINCT e.src ORDER BY e.src))[1:3]
           FROM kg_edges e JOIN kg_answers a ON a.question_id = e.src
           WHERE e.type = 'tests' AND e.dst = ANY(%s)
           GROUP BY e.dst HAVING count(DISTINCT e.src) >= 3 ORDER BY e.dst LIMIT 1""",
        (sorted(live.kg.micro),),
    ).fetchone()
    plan = {"week": {"blocks": [{"micro": topic}]}}
    submit_world = SimpleNamespace(lock=RLock(), store=live_store, profile=live_store.profile,
                                   latest=lambda sid: (1, plan))
    submits = []
    student_rows, evidence_rows = [], []
    expected_events = set()
    for student_index, profile in enumerate(profiles):
        sid = profile["id"]
        visible = StudentProfile(**to_profile_dict(profile, live.kg, live.c2l))
        student_rows.append((sid, visible.model_dump_json()))
        rng = random.Random(f"T107:{sid}:{profile['goal']['type']}:{profile['year']}")
        graded, answers = [], []
        for index, (question, day) in enumerate(zip(rng.sample(questions, len(questions)), (0, 7, 29), strict=True)):
            correct = rng.choice([False, True, True])
            if flip and student_index == index == 0:
                correct = not correct
            answer = Answer(item_id=question, response=0, hints=rng.randrange(3),
                            confidence=rng.randrange(1, 4), seconds=rng.randrange(10, 90))
            answers.append(answer)
            attempts, minutes = 1 + answer.hints, round(answer.seconds / 60, 2)
            graded.append({"item": {"id": question}, "correct": correct, "attempts": attempts, "minutes": minutes})
            event_id = len(evidence_rows) + 1
            event = EvidenceEvent(event_id=event_id, student_id=sid, node_id=topic, item_id=question,
                                  signal_type="diagnostic_quiz", raw_score=100 if correct else 0, attempts=attempts,
                                  time_spent_mins=minutes, expected_time_mins=1, timestamp_days=day)
            evidence_rows.append((event_id, sid, event.model_dump_json()))
            expected_events.add((sid, event_id))
        submits.append((sid, graded, answers))

    # Seed at the persisted live boundary. The production worker reads the real v1 store and applies both rules.
    live_store.db.executemany("INSERT INTO students VALUES (?, ?)", student_rows)
    live_store.db.executemany("INSERT INTO evidence_log VALUES (?, ?, ?)", evidence_rows)
    live_store.db.commit()
    epoch = live_store.db.execute("SELECT 'evidence_log'::regclass::oid::integer").fetchone()[0]
    store.migrate(conn)
    connect = shadow.connect

    def scoped_connect():
        scoped = connect()
        scoped.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema)))
        return scoped

    with monkeypatch.context() as patch:
        patch.setattr(shadow, "connect", scoped_connect)
        try:
            for sid, graded, answers in submits:
                shadow.record_submit_async(submit_world, sid, topic, graded, answers, 0, set())
        finally:
            shadow.flush()

    engine = Engine(conn, migrate=False, seed_all=False, read_only=True, initialize_versions=False)
    assert (engine.config_version, engine.fsrs_version, engine.item_version) == (1, 1, 1)
    assert engine.cfg == Config()
    assert engine.core.weights == DEFAULT_WEIGHTS
    now = shadow.live_at(36)
    results = []
    for profile in profiles:
        sid = profile["id"]
        skills = store.load_states(conn, sid)
        units = store.load_states(conn, sid, unit=True)
        assert skills and units
        assert replay(conn, sid) == skills
        assert replay(conn, sid, unit=True) == units
        skill_views = [asdict(view) for view in sorted(engine.read_all(sid, now), key=lambda view: view.skill_id)]
        unit_views = [asdict(engine.core.view(units[key], now, 1.0)) for key in sorted(units)]
        results.append({"skills": skill_views, "units": unit_views})

    verdicts = conn.execute("SELECT student_id, unit_id, at, rule, proven, detail FROM p2_shadow_verdicts").fetchall()
    for rule in ("v1", "v2"):
        observed = {(sid, detail["event_id"]) for sid, _, _, emitted, _, detail in verdicts if emitted == rule}
        assert observed == expected_events, rule
    triggers = []
    triggered_events = set()
    for sid, unit, name, inputs, fired_at, action in conn.execute(
        "SELECT student_id, unit_id, trigger, inputs, fired_at, action FROM p2_trigger_log"
    ):
        # The relation OID labels a physical reset generation and changes in a fresh schema.
        generation, event_id = f"v1:{epoch}:{sid}:", inputs["event_id"]
        assert event_id.startswith(generation)
        live_id = int(event_id.removeprefix(generation))
        triggered_events.add((sid, live_id))
        triggers.append((sid, unit, name, {**inputs, "event_id": live_id}, fired_at, action))
    assert triggered_events == expected_events
    payload = {"state": results, "verdicts": sorted(verdicts, key=_json), "triggers": sorted(triggers, key=_json)}
    print(f"shadow replay {len(expected_events)} live events, {len(verdicts)} verdicts, {len(triggers)} trigger rows")
    return hashlib.sha256(_json(payload).encode()).hexdigest()


def test_engine2_cohort_replays_identically(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "1")
    profiles = _cohort()
    digests = []
    for flip in (False, False, True):
        with isolated_db() as conn:
            digests.append(_record(conn, profiles, monkeypatch, flip=flip))
    print(f"engine2 cohort {len(profiles)} students, run 1 {digests[0]}, run 2 {digests[1]}, flipped {digests[2]}")
    assert digests[0] == digests[1]
    assert digests[0] != digests[2]
