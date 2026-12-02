"""The first candidate wave must reach real planner quiz pools through tests edges."""

import json
import os
from functools import cache
from pathlib import Path

import pytest

from evals.learning_loop.question_wave import audit_wave, generate_wave
from evals.metamorphic import run as meta


def test_question_wave_reaches_all_targeted_skills(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for the generated question wave")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    groups = generate_wave(seed=0)
    assert groups == generate_wave(seed=0)
    report = audit_wave(groups)
    assert report["draft_questions"] == 48
    assert set(report["skills"]) == {
        "normal_shear_stress",
        "partial_derivatives",
        "process_concept",
        "separable_linear_first_order",
    }
    for skill, row in report["skills"].items():
        before = 2 if skill == "partial_derivatives" else 0
        assert row["eligible_before"] == before
        quizzes = 11 if skill in {"process_concept", "separable_linear_first_order"} else 12
        assert row["eligible_after"] == before + quizzes
        assert row["drafts_eligible"] == quizzes
        assert len(row["drafts_as_exercise"]) == 12 - quizzes
        assert not row["drafts_missing"]
        assert len(row["reasoning_forms_eligible"]) >= 3
    shipped = report["global_pools"]["shipped"]
    staged = report["global_pools"]["with_draft"]
    assert staged["eligible_generated_skill_question_pairs"] == shipped["eligible_generated_skill_question_pairs"] + 46
    assert staged["zero_eligible"] == shipped["zero_eligible"] - 3
    assert staged["below_minimum"] == shipped["below_minimum"] - 4


def test_priority_wave_reaches_cohort_blockers_and_economics(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for the generated question wave")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = audit_wave(generate_wave(wave="priority"))
    assert report["draft_questions"] == 96
    assert set(report["skills"]) == {
        "glm_components",
        "knn_classifier",
        "memory_hierarchy",
        "multivariable_chain_rule",
        "preorder_traversal",
        "programming_paradigms_overview",
        "rnn_intro",
        "stress_strain_relation",
    }
    for row in report["skills"].values():
        assert not row["drafts_missing"]
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) == 12
        assert row["eligible_after"] >= row["eligible_before"] + 11
        assert len(row["reasoning_forms_eligible"]) >= 3


def test_draft_memory_items_support_due_review_after_pool_exhaustion(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for the generated question wave")
    from evals.learning_loop.candidate_bank import staged_generated_questions
    from evals.learning_loop.memory_questions import generate
    from evals.learning_loop.run import Scenario, build_report

    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    scenarios = tuple(Scenario(sid, "memory_hierarchy", "GOAL_SDE") for sid in ("C006", "S026"))
    stock = build_report(meta.build_world(), scenarios=scenarios, fresh_review=True)
    with staged_generated_questions(generate(seed=0), graph="cs"):
        candidate = build_report(meta.build_world(), scenarios=scenarios, fresh_review=True)

    for before, after in zip(stock["journeys"], candidate["journeys"], strict=True):
        assert before["proof"]["demonstrated"] and after["proof"]["demonstrated"]
        assert before["first_return_review"]["fresh_eligible_pool"] == 0
        review = after["first_return_review"]
        assert review["retained_proof_in_perfect_answer_replay"]
        assert review["after"]["budget_minutes"] == before["snapshots"]["after_budget_change"]["budget_minutes"]
        assert not review["after"]["violations"]


@pytest.mark.parametrize("wave", ["scale", "residual"])
def test_wave_has_traceable_curriculum_and_supporting_sources(wave):
    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / f"evals/learning_loop/fixtures/{wave}_sources.json").read_text())
    skills = {
        tag["skill"]
        for rows in generate_wave(wave=wave).values()
        for item in rows
        for tag in item["tests"]
    }
    assert set(manifest) == skills

    def ids(node):
        if isinstance(node, dict):
            if "id" in node:
                yield node["id"]
            for value in node.values():
                yield from ids(value)
        elif isinstance(node, list):
            for item in node:
                yield from ids(item)

    @cache
    def inventory(path):
        return set(ids(json.loads((root / path).read_text())))

    for skill, row in manifest.items():
        assert skill in inventory(row["curriculum"]["path"])
        assert row["evidence"]
        for source in row["evidence"]:
            if source["kind"] == "reference":
                assert source["url"].startswith("https://") and source["section"]
            else:
                assert source["id"] in inventory(source["path"])
