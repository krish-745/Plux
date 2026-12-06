"""A strong-source diagnostic at or above the live proof bar proves a topic; below it, weak evidence only. Course grades
and self-claims never prove. Graph-only (no World, no reset), so it runs in seconds."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
import pytest

from experiments.prototype_1_3 import diagnostic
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
    kg, c2l = pg_graph.make_world()
    from experiments.prototype_1_3.event_store import Store as EventStore
    from experiments.prototype_1_3.schemas import Calibration

    store = EventStore.__new__(EventStore)
    store.kg, store.calib = kg, Calibration()
    return kg, c2l, store


def _profile(world, sid):
    kg, c2l, _ = world
    raw = R.read_visible_student(sid, STUDENTS)
    return raw, R.profile_dict(raw, kg, c2l)


def test_the_bar_is_the_live_one():
    from experiments.core_loop_final.config import LoopConfig
    from experiments.core_loop_final.mastery import _CUT_PARAMS

    assert diagnostic.PROVE_BAR == _CUT_PARAMS[LoopConfig().mastery_cut]["bar"] == 0.75
    assert diagnostic.proves(0.75) and not diagnostic.proves(0.74) and not diagnostic.proves(None)


def test_every_student_strong_diagnostic_at_the_bar_proves_and_nothing_else_does(world):
    from experiments.prototype_1_3 import kt_variants as V
    from experiments.prototype_1_3.schemas import StudentProfile
    from prototype.api.engine import BELIEF_VARIANT

    _, _, store = world
    proven_somewhere = weak_somewhere = 0
    for sid in R.student_ids(STUDENTS):
        _, p = _profile(world, sid)
        prof = StudentProfile(**p)
        for leaf, score in p["diagnostic_strong"].items():
            st = store.topic_prior(prof, leaf)
            assert st.proficiency_demonstrated == diagnostic.proves(score), (sid, leaf, score)
            assert st.assessments_taken == 0  # never shown as earned live
            # the API's planning projection (V7 floor decay re-runs the proof gates) keeps a diagnostic proof
            with V.installed(V.VARIANTS[BELIEF_VARIANT]):
                kept = diagnostic.project(st, 30.0, store.calib).proficiency_demonstrated
            assert kept == diagnostic.proves(score), (sid, leaf, score)
            proven_somewhere += st.proficiency_demonstrated
            weak_somewhere += not st.proficiency_demonstrated
        # without the diagnostic, grades and claims alone never prove a topic
        bare = StudentProfile(**{**p, "prior_diagnostic": {}, "diagnostic_strong": {}})
        for leaf in set(p["self_declared_skills"]) | set(p["diagnostic_strong"]):
            assert not store.topic_prior(bare, leaf).proficiency_demonstrated, (sid, leaf)
    assert proven_somewhere and weak_somewhere


def test_demo_students(world):
    _, p = _profile(world, "C011")
    assert any(diagnostic.proves(s) for s in p["diagnostic_strong"].values())
    assert set(p["diagnostic_as_of"]) == set(p["prior_diagnostic"])
    _, p = _profile(world, "N01")  # arrays 80% proves, recursion 41% does not
    assert any(diagnostic.proves(s) for s in p["diagnostic_strong"].values())
    assert not all(diagnostic.proves(s) for s in p["diagnostic_strong"].values())
    for sid in ("N01", "C011", "S037"):  # onboarding diagnostics, dated before the demo date
        assert set(_profile(world, sid)[1]["diagnostic_as_of"].values()) <= {"2026-10-01"}, sid


def test_label_names_the_diagnostic_and_its_date():
    from prototype.api.views import diagnostic_label

    assert diagnostic_label("2026-11-01") == "from your diagnostic, 1 Nov 2026"
    assert diagnostic_label(None) == "from your diagnostic"


def test_claim_against_a_lower_diagnostic_says_both():
    from prototype.api.views import claim_gap_label, claim_word

    assert claim_word(0.55) == "intermediate" and claim_word(0.85) == "advanced" and claim_word(None) is None
    assert claim_gap_label("intermediate", "2026-11-01", 41) == "You said intermediate; your diagnostic on 1 Nov showed 41%"
