"""Replay the measured continuation cases through the real planner."""

import os
from collections import Counter
from contextlib import ExitStack, contextmanager
from threading import local

import pytest
import yaml

from evals.learning_loop.bank_comparison import _new_world, _waves
from evals.learning_loop.candidate_bank import staged_generated_questions
from evals.learning_loop.continuation import _trial, replay_continuation
from evals.metamorphic import run as meta
from experiments.prototype_1_3 import micro, settings
from prototype.api import db, engine, kg_read, llm

PREREQUISITE = "programming_paradigms_overview"
DEPENDENT = "compiler_vs_interpreter"


@pytest.fixture
def world(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("explicit disposable PostgreSQL required for the staged bank replay")
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("P1_PRESET", "d019")
    monkeypatch.setenv("P1_KG_FROM_PG", "1")
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    monkeypatch.setattr(db, "_local", local())
    monkeypatch.setattr(engine, "_world", None)
    monkeypatch.setattr(kg_read, "_ROWS", None)
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(llm, "_preflight", None)
    monkeypatch.setattr(settings, "ACTIVE", settings.ACTIVE.copy())
    assert meta._ensure_env_and_db()
    with _new_world():
        pass
    with ExitStack() as stack:
        stack.callback(db._local.conn.close)
        groups = _waves(["first", "priority", "scale"], 0)
        assert sum(map(len, groups.values())) == 638
        for graph, items in sorted(groups.items()):
            stack.enter_context(staged_generated_questions(items, graph=graph))
        yield stack.enter_context(_new_world())


@contextmanager
def learner(world, student):
    path = dict(meta.discover_dev_students())[student]
    meta._ensure_student_loaded(world, student, yaml.safe_load(path.read_text(encoding="utf-8")))
    clone = meta._clone_student(world, student, "learning_loop")
    try:
        yield clone
    finally:
        meta._drop_student(world, clone)


def test_paired_measured_cases(world):
    reports = {}
    original_queue = micro.course_topics
    for student, prerequisite in (
        ("C003", PREREQUISITE),
        ("C021", PREREQUISITE),
        ("T09", PREREQUISITE),
        ("S005", "area_moment_of_inertia"),
        ("S053", "area_moment_of_inertia"),
        ("S1025", "normal_shear_stress"),
    ):
        with learner(world, student) as clone:
            report = replay_continuation(world, clone, prerequisite)
        assert report["error"] is None
        reports[student] = report["dependents"]
        assert micro.course_topics is original_queue

    assert reports["C003"]["classes_objects_methods"]["remaining_prerequisites"] == ["c_struct_basics"]
    assert reports["C003"]["classes_objects_methods"]["outcome"] == "remaining_prerequisite"
    assert not reports["C003"]["classes_objects_methods"]["candidate_scheduled"]
    assert reports["S1025"]["couette_flow"]["outcome"] == "already_scheduled"
    assert not reports["C021"][DEPENDENT]["prerequisite_demonstrated_at_clearance"]
    dependents = [dependent for report in reports.values() for dependent in report.values()]
    assert Counter(case["outcome"] for case in dependents) == {
        "remaining_prerequisite": 39,
        "prerequisite_not_in_week": 12,
        "allocation_changed": 3,
        "no_room": 2,
        "already_scheduled": 1,
    }
    assert sum(case["stock_scheduled"] for case in dependents) == 1
    assert sum(case["candidate_scheduled"] for case in dependents) == 1
    trials = [trial for case in dependents for trial in case.get("trials", ())]
    assert len(trials) == 59
    assert all(not trial["violations"] and trial["minutes"] <= trial["budget_minutes"] for trial in trials)
    for student, skill in (("C021", DEPENDENT), ("T09", DEPENDENT), ("S1025", "newton_viscosity")):
        dependent = reports[student][skill]
        assert any(skill in trial["added"] and trial["changed_protected_blocks"] for trial in dependent["trials"])


@pytest.mark.parametrize("constraint", ["no_material", "no_room"])
def test_continuation_respects_material_and_capacity(world, monkeypatch, constraint):
    build_week = micro.build_week

    def constrained(profile, goal, kg, states, *args, **kwargs):
        gate = states[PREREQUISITE]
        if not (gate.routine_unlocked or gate.proficiency_demonstrated):
            return build_week(profile, goal, kg, states, *args, **kwargs)
        if constraint == "no_room":
            capped = profile.model_copy(update={"weekly_hours_available": 1 / 60})
            return build_week(capped, goal, kg, states, *args, **kwargs)
        resources = kg.resources_for
        with monkeypatch.context() as material:
            material.setattr(kg, "resources_for", lambda skill: [] if skill == DEPENDENT else resources(skill))
            return build_week(profile, goal, kg, states, *args, **kwargs)

    monkeypatch.setattr(micro, "build_week", constrained)
    with learner(world, "C021") as clone:
        report = replay_continuation(world, clone, PREREQUISITE)
    assert report["error"] is None
    dependent = report["dependents"][DEPENDENT]
    assert dependent["outcome"] == constraint, dependent
    assert not dependent["stock_scheduled"] and not dependent["candidate_scheduled"]
    if constraint == "no_room":
        assert dependent["trials"]
        assert all(trial["budget_minutes"] == 1 and not trial["violations"] for trial in dependent["trials"])
    else:
        assert "trials" not in dependent


def test_same_course_swap_preserves_due_review():
    review = {"micro": "reviewed", "reason": "BRIDGE_VERIFY", "items": [{"id": "fresh_check", "minutes": 5}]}
    lesson = {"micro": "next_lesson", "reason": "COURSE_PATH", "course": "CSX22", "items": [{"minutes": 15}]}
    week = {
        "blocks": [review, lesson], "reviews_due": ["reviewed"], "self_study": [], "minutes": 20, "budget_minutes": 20,
    }
    dependent = {**lesson, "micro": DEPENDENT}
    candidate = {**week, "blocks": [review, dependent]}
    assert _trial({"week": week}, {"week": candidate}, "CSX22", DEPENDENT, set(), [])["outcome"] == "scheduled"

    changed_review = {**review, "items": [{"id": "different_check", "minutes": 5}]}
    candidate["blocks"] = [changed_review, dependent]
    trial = _trial({"week": week}, {"week": candidate}, "CSX22", DEPENDENT, set(), [])
    assert trial["outcome"] == "allocation_changed"
    assert trial["changed_protected_blocks"] == ["reviewed"]
