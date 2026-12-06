"""The seed reads what each visible profile says, for every student of a kind (PS section 4: no hand-tuned personas).

Builds only the graph from the test database (no World, no reset), so it runs in seconds."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
import pytest

from experiments.prototype_1_3 import realdata as R

ROOT = Path(__file__).resolve().parents[3]
STUDENTS = ROOT / "evals" / "students"


@pytest.fixture(scope="module")
def world():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as c:
            if not c.execute("SELECT to_regclass('kg_courses')").fetchone()[0]:
                pytest.skip("the test database has no graph yet: run the API test suite once")
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    from prototype.api import pg_graph, programmes

    programmes.install()
    return pg_graph.make_world()


def _profile(world, sid):
    kg, c2l = world
    raw = R.read_visible_student(sid, STUDENTS)
    return raw, R.profile_dict(raw, kg, c2l)


def _backlogs(world, p):
    from experiments.prototype_1_3 import macro
    from experiments.prototype_1_3.schemas import StudentProfile

    return macro.requirements(StudentProfile(**p), world[0]).backlog_cores


def test_no_phantom_backlogs_for_any_student(world):
    """A past core is a backlog only when the record shows it failed (fix 6: courses_outside_kb, unshared
    transcripts and courses added to the graph after the records were made are not failures)."""
    aliases = R.load_aliases()
    for sid in R.student_ids(STUDENTS):
        raw, p = _profile(world, sid)
        real = {aliases.get(c, c) for c in raw.get("backlogs") or []}
        assert set(_backlogs(world, p)) <= real, sid


def test_branch_courses_outside_the_record_count_as_completed_without_a_grade(world):
    raw, p = _profile(world, "C009")  # BS Economics, semester 6: semesters 3 to 5 not on the record
    assert raw["courses_outside_kb"] > 0
    filled = set(p["courses_not_on_record"]) - R.NOT_YET_ON_STUDENT_RECORDS
    assert filled and len(filled) <= raw["courses_outside_kb"]
    assert all(p["completed_courses"][c] is None for c in filled)  # no grade added
    assert "IKX01" in p["courses_not_on_record"] and "IKX01" not in p["completed_courses"]
    assert _backlogs(world, p) == []


def test_a_real_failed_course_stays_a_backlog(world):
    raw, p = _profile(world, "S010")
    assert "MEX04" in (raw.get("backlogs") or [])
    assert "MEX04" in _backlogs(world, p)
    assert "MEX04" not in p.get("courses_not_on_record", [])


def test_claims_register_on_every_goals_cards(world):
    """Fix 4: a quant or AI claim becomes a belief, not only the 23 sample cards' claims."""
    raw, p = _profile(world, "C011")  # claims statistics, linear_algebra, probability
    assert {cl["card"] for cl in raw["skill_claims"]} >= {"probability", "linear_algebra"}
    assert p["self_declared_skills"], "quant/maths claims never became beliefs"
    kg, c2l = world
    for card in ("probability", "linear_algebra", "q_combinatorics_ev", "u_gs_prelims"):
        assert c2l.get(card), card
    claimed = 0
    for sid in R.student_ids(STUDENTS):
        raw, p = _profile(world, sid)
        if any(c2l.get(cl["card"]) for cl in raw.get("skill_claims") or []):
            claimed += 1
            assert p["self_declared_skills"], sid


def test_outside_claims_come_back_apart(world):
    kg, _ = world
    _, outside = R.extend_card_leaves({}, kg)
    assert outside.get("customer_interviews") and outside.get("q_market_making")
    assert not any(s in kg.micro for skills in outside.values() for s in skills)


def test_profile_diagnostic_is_a_deterministic_prior(world):
    """Fix 2: the profile's earlier diagnostic moves the topic's prior (a calibration check); below the live proof bar
    it does not prove (the strong-diagnostic proof is test_diagnostic_proof.py)."""
    from experiments.prototype_1_3 import diagnostic
    from experiments.prototype_1_3.event_store import Store as EventStore
    from experiments.prototype_1_3.schemas import Calibration, StudentProfile

    kg, _ = world
    raw, p = _profile(world, "C011")
    assert raw["diagnostic"] and p["prior_diagnostic"]
    leaf, score = next((lf, s) for lf, s in p["prior_diagnostic"].items() if not diagnostic.proves(s))
    store = EventStore.__new__(EventStore)
    store.kg, store.calib = kg, Calibration()
    with_prior = store.topic_prior(StudentProfile(**p), leaf)
    without = store.topic_prior(StudentProfile(**{**p, "prior_diagnostic": {}}), leaf)
    assert with_prior.check_belief is not None and with_prior.check_belief.check_id == diagnostic.PROFILE_CHECK_ID
    assert without.check_belief is None
    assert not with_prior.proficiency_demonstrated and with_prior.assessments_taken == without.assessments_taken
    again = store.topic_prior(StudentProfile(**p), leaf)
    assert again.model_dump() == with_prior.model_dump()  # deterministic
    hi = diagnostic.apply_prior(without, 1.0, store.calib)
    lo = diagnostic.apply_prior(without, 0.0, store.calib)
    assert hi.check_belief.p_mastery > lo.check_belief.p_mastery


def test_every_profile_with_a_mapped_diagnostic_gets_a_prior(world):
    _, c2l = world
    for sid in R.student_ids(STUDENTS):
        raw, p = _profile(world, sid)
        mapped = [d for d in raw.get("diagnostic") or [] if c2l.get(d["card"]) and d.get("score_pct") is not None]
        assert bool(mapped) == bool(p["prior_diagnostic"]), sid


def test_learning_preference_reaches_the_planner(world):
    """Fix 3: resource_style maps to preferred_modalities for every student, and the planner orders by it."""
    kg, _ = world
    seen = set()
    for sid in R.student_ids(STUDENTS):
        raw, p = _profile(world, sid)
        assert p["preferred_modalities"] == R.modalities(raw.get("preferences")), sid
        assert set(p["preferred_modalities"]) <= set(R.MODALITIES)
        seen.add(tuple(p["preferred_modalities"]))
    assert len(seen) >= 4  # not everyone on the old ["short_video"] default
    skill = next(s for s, rs in kg.learning.items() if {r.role for r in rs} >= {"teach", "video", "practice"})
    first = {m: kg.learn_from(skill, [m])[0].role for m in R.MODALITIES}
    assert first == {"short_video": "video", "reading": "teach", "practice": "practice"}
