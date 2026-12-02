"""Run and replay Engine2 twice on the synthetic invariant cohort in fresh Postgres schemas."""

import hashlib
import json
import random
from dataclasses import asdict, replace
from datetime import timedelta

from evals.invariants.planner import cohort_paths, load_yaml
from evals.students.cohort150 import build_heldout
from prototype.api.engine2 import store
from prototype.api.engine2.config import Config
from prototype.api.engine2.engine import Engine, replay
from prototype.api.engine2.memory import DEFAULT_WEIGHTS
from prototype.api.tests.conftest import client  # noqa: F401

from .conftest import isolated_db
from .test_replay import answer_events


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


def _record(conn, profiles):
    engine = Engine(conn, seed_all=False)
    assert (engine.config_version, engine.fsrs_version, engine.item_version) == (1, 1, 1)
    assert engine.cfg == Config()
    assert engine.core.weights == DEFAULT_WEIGHTS
    base_events = answer_events(conn)
    now = base_events[-1].at + timedelta(days=7)
    results = []
    for profile in profiles:
        sid = profile["id"]
        # Fixed synthetic answers exercise different evidence paths without using a grade prior or hidden labels.
        rng = random.Random(f"T107:{sid}:{profile['goal']['type']}:{profile['year']}")
        questions = rng.sample([event.question_id for event in base_events], len(base_events))
        for index, (event, question) in enumerate(zip(base_events, questions, strict=True)):
            engine.on_event(replace(
                event, event_id=f"{sid}:{index}", student_id=sid, question_id=question,
                correct=rng.choice([False, True, True]), hints=rng.randrange(3),
                confidence=rng.randrange(1, 4), time_spent_s=rng.randrange(10, 90), expected_time_s=60,
            ))
        skills = store.load_states(conn, sid)
        units = store.load_states(conn, sid, unit=True)
        assert skills and units
        assert replay(conn, sid) == skills
        assert replay(conn, sid, unit=True) == units
        skill_views = [asdict(view) for view in sorted(engine.read_all(sid, now), key=lambda view: view.skill_id)]
        unit_views = [asdict(engine.core.view(units[key], now, 1.0)) for key in sorted(units)]
        results.append({"skills": skill_views, "units": unit_views})
    return json.dumps(results, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      default=lambda at: at.isoformat()).encode()


def test_engine2_cohort_replays_identically(client):
    profiles = _cohort()
    digests = []
    for _ in range(2):
        with isolated_db() as conn:
            digests.append(hashlib.sha256(_record(conn, profiles)).hexdigest())
    print(f"engine2 cohort {len(profiles)} students; run 1 {digests[0]}; run 2 {digests[1]}")
    assert digests[0] == digests[1]
