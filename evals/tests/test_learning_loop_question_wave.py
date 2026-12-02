"""The first candidate wave must reach real planner quiz pools through tests edges."""
import os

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
        "normal_shear_stress", "partial_derivatives", "process_concept", "separable_linear_first_order",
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
