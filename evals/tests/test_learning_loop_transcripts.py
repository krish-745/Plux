"""Check transcript intake against the stock planner and disposable PostgreSQL."""

import copy
import os
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from evals.learning_loop.transcripts import STUDENTS, _adapt_profile, _prior_low_cpi, _transcript_courses, build_intake
from evals.metamorphic import run as meta


def test_attempts_keep_latest_grade_earned_credit_and_cpi_choices_distinct():
    def attempt(code, semester, grade, points, **fields):
        return {"code": code, "semester": semester, "attempt": 1, "grade": grade, "grade_point": points, **fields}

    raw = {
        "semester": 7,
        "courses_completed": [
            attempt("repeat", 6, "DD", 4),
            attempt("repeat", 2, "BB", 8),
            attempt("earned", 4, "F", 0),
            attempt("earned", 2, "AB", 9),
            attempt("unknown", 4, None, None),
            attempt("incomplete", 4, "I", None),
            attempt("deferred", 4, "X", None),
            attempt("lapsed", 4, "F", 0, was="I"),
            attempt("elective_f", 4, "F", 0, de_group="DE-I"),
            attempt("elective_ok", 6, "CD", 5, de_group="DE-I"),
            attempt("alias_missing", 2, "AA", 10),
        ],
        "backlogs": ["lapsed"],
    }
    original = copy.deepcopy(raw)
    catalogue = {a["code"] for a in raw["courses_completed"]} - {"alias_missing"}
    row = {"issues": []}
    completions, courses = _transcript_courses(raw, catalogue, {"alias_missing": "absent"}, row)
    assert raw == original
    assert {a["code"]: a["grade_point"] for a in completions} == {
        "repeat": 4, "earned": 9, "unknown": None, "elective_ok": 5,
    }
    assert courses["repeat"]["latest_attempt"]["grade_point"] == 4
    assert courses["repeat"]["cpi_counted_attempt"]["grade_point"] == 8
    assert courses["earned"]["latest_status"] == "failed"
    assert courses["earned"]["credit_attempt"]["grade_point"] == 9
    assert courses["unknown"]["latest_status"] == "unknown"
    assert courses["incomplete"]["latest_status"] == courses["deferred"]["latest_status"] == "transitional"
    assert courses["lapsed"]["counts_as_open_backlog"]
    assert not courses["elective_f"]["counts_as_open_backlog"]
    assert courses["elective_f"]["cpi_counted_attempt"]["code"] == "elective_ok"
    assert not courses["absent"]["in_catalogue"]
    assert {
        ("transcript_course_outside_catalogue", "absent"),
        ("repeat_history_unrepresented", "repeat"),
        ("latest_attempt_cannot_share_earned_credit_slot", "earned"),
        ("unknown_completion_grade", "unknown"),
        ("transitional_grade_unrepresented", "incomplete"),
        ("known_grade_matches_unknown_sentinel", "elective_ok"),
        ("backlog_has_no_explicit_profile_field", "lapsed"),
    } <= {(issue["code"], issue.get("course")) for issue in row["issues"]}


@pytest.mark.parametrize(
    ("cpi_history", "expected"),
    [((), 0), ((4.8,), 0), ((4.8, 4.7), 1), ((4.8, 5.1, 4.9), 0), ((4.8, None, 4.9), 0)],
)
def test_standing_counts_prior_low_terms(cpi_history, expected):
    terms = [{"semester": n, "cpi": cpi} for n, cpi in enumerate(cpi_history, 1)]
    assert _prior_low_cpi(terms[::-1]) == expected


def test_registration_retains_missing_alias_and_reports_explicit_empty_lock(monkeypatch):
    from prototype.api import goal_graphs

    monkeypatch.setattr(goal_graphs, "plan_scope", lambda kg, goal: {"plan_mode": "weekly"})
    world = SimpleNamespace(kg=SimpleNamespace(seed={}, courses={}), c2l={})
    raw = {
        "id": "R000",
        "programme": {"name": "cse"},
        "goal": {"type": "sde"},
        "year": 5,
        "semester": 9,
        "semesters_left": {"normal": 0, "max": 4},
        "semester_record": [],
        "cgpa": {"value": None},
        "courses_completed": [],
        "backlogs": [],
        "constraints": {"hours_per_week": {"value": 5}},
        "registered_this_semester": [{"code": "source_code", "why": "backlog"}],
    }
    row = {"issues": []}
    profile = _adapt_profile(world, raw, {"source_code": "missing"}, row)
    assert (profile.current_semester, profile.last_semester) == (9, 12)
    assert not profile.cgpa_known
    assert profile.registered_courses == ["missing"]
    assert row["registration"]["outside_catalogue"] == ["missing"]
    assert {"code": "registration_course_outside_catalogue", "courses": ["missing"]} in row["issues"]

    row = {"issues": []}
    profile = _adapt_profile(world, {**raw, "registered_this_semester": []}, {}, row)
    assert profile.registered_courses == []
    assert row["registration"]["lock_representable"] is False
    assert {"code": "empty_registration_lock_unrepresented"} in row["issues"]


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable P1_TEST_DB_ADMIN and funda_test_ P1_TEST_DB to run the transcript eval")
    with pytest.MonkeyPatch.context() as env:
        data_dir = str(tmp_path_factory.mktemp("transcript-state"))
        env.setenv("P1_DATA_DIR", data_dir)
        env.setenv("P1_STUDENTS_DIR", data_dir)
        env.setenv("P1_STUDENTS", "")
        assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
        env.setenv("P1_STUDENTS", "")
        world = meta.build_world()
        assert not world.seed_ids
        seen_by_solver = {}
        solve = world.buddy._macro

        def record_input(sid):
            seen_by_solver[sid] = world.profile(sid).model_dump(mode="json")
            return solve(sid)

        with patch.object(world.buddy, "_macro", record_input):
            receipt = build_intake(world)
        assert seen_by_solver == {r["student"]: r["effective_profile"] for r in receipt["profiles"]}
    return receipt


def test_visible_cohort_uses_exact_semester_and_registration_before_solving(report):
    rows = {r["student"]: r for r in report["profiles"]}
    assert tuple(rows) == STUDENTS
    assert report["population"]["gold_included"] is False
    assert Counter(row["source"]["programme"]["branch"] for row in rows.values()) == {"aids": 9, "cse": 22}
    assert sum(group["profiles"] for group in report["by_programme_and_goal"]) == 31
    assert report["counts"]["profiles_with_registration_loaded"] == 31
    assert report["counts"]["status"].get("error", 0) == 0
    assert report["counts"]["status"]["saved"] > 0
    for row in rows.values():
        source, p, reg = row["source"], row["effective_profile"], row["registration"]
        assert source["semester"] == p["current_semester"]
        assert p["last_semester"] == p["current_semester"] + source["semesters_left"]["max"] - 1
        assert p["registered_courses"] == sorted({item["resolved_code"] for item in reg["source_resolved"]})
        if row["status"] == "saved":
            assert row["saved_version"] == 1
            assert row["verifier_errors"] == []
            assert reg["candidate_matches_source"]
            assert reg["stored_after_plan"] == p["registered_courses"]
        elif row["status"] == "rejected":
            assert row["saved_version"] is None
            assert row["verifier_errors"]
        else:
            assert row["status"] == "solver_stop"
            assert row["saved_version"] is None
            assert row["solver"]["conflict"]
            assert "first_week" not in row
    delayed = rows["R022"]["effective_profile"]
    assert (delayed["current_semester"], delayed["last_semester"]) == (11, 12)
    assert rows["R013"]["effective_profile"]["completed_courses"]["CSX09"] == 0.4
    assert rows["R013"]["courses"]["CSX09"]["cpi_counted_attempt"]["grade_point"] > 4
    assert rows["R022"]["solver"]["conflict"] == ["OFFERED_CSX50"]


def test_first_week_receipts_trace_exact_skills_and_never_mint_proof(report):
    assert report["replay"]["status"] == "not_run"
    for row in report["profiles"]:
        evidence = row["evidence"]
        assert evidence["source_summaries"]["quiz"] >= 3
        assert evidence["recorded_question_exposures"] == evidence["stored_events"] == 0
        assert evidence["proven_skills"] == []
        assert any(issue["code"] == "unsupported_summary_signal" for issue in row["issues"])

    gaps = report["counts"]["material_gaps"]
    assert gaps
    for gap in gaps:
        assert gap["learner_count"] == sum(gap["learner_status"].values()) == len(gap["learners"])
        expected = [
            row["student"] for row in report["profiles"]
            if any(
                (local["skill"], local["kind"]) == (gap["skill"], gap["kind"])
                for local in row.get("first_week", {}).get("material_gaps", [])
            )
        ]
        assert gap["learners"] == expected
