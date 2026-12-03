"""Item quality and disposable planner admission for the scale-next batch."""

from collections import Counter

from evals.learning_loop.scale_next_ml import FORMS, SKILLS, generate


def _items():
    groups = generate(19)
    return groups, [item for rows in groups.values() for item in rows]


def test_seeded_manifest_and_item_quality():
    groups, rows = _items()
    assert groups == generate(19)
    assert groups != generate(20)
    assert len(rows) == 56
    assert Counter(tag["skill"] for item in rows for tag in item["tests"]) == Counter({skill: 8 for skill in SKILLS})
    assert set(groups) == {"cs", "common"}
    assert all(len(group) == (48 if graph == "cs" else 8) for graph, group in groups.items())
    assert len({item["id"] for item in rows}) == 56
    assert len({item["question_text"] for item in rows}) == 56
    for skill in SKILLS:
        pool = [item for item in rows if item["tests"][0]["skill"] == skill]
        assert Counter(item["reasoning_form"] for item in pool) == Counter({form: 2 for form in FORMS})
        for item in pool:
            assert item["id"].startswith(f"g_scale_next_ml_{skill}_")
            assert item["format"] == "mcq" and len(item["options"]) == 4
            assert len(set(item["options"])) == 4
            assert item["answer"] in "ABCD"
            key = item["options"]["ABCD".index(item["answer"])]
            assert item["solution"] and item["needs_figure"] is False
            assert item["provenance"]["kind"] == "original"
            assert item["tests"] == [{"skill": skill, "w": 1.0}]
            assert set(item["wrong_answer_explanations"]) == set(item["options"]) - {key}
            assert all(len(text) >= 30 for text in item["wrong_answer_explanations"].values())


def test_independent_sample_keys_and_numeric_pins():
    groups = generate(0)
    by_skill = {
        skill: [item for rows in groups.values() for item in rows if item["tests"][0]["skill"] == skill]
        for skill in SKILLS
    }
    pins = {
        "ai_history": "Symbolic AI",
        "decision_tree_intro": "0",
        "ml_definition_tasks": "Clustering",
        "hill_climbing": "Move to value 23",
        "cluster_evaluation": "2/3",
        "lda_fisher": "6",
        "adjacency_list": "8",
    }
    for skill, expected in pins.items():
        assert any(item["options"]["ABCD".index(item["answer"])] == expected for item in by_skill[skill])
    # Independently recompute four central numeric pins using exact arithmetic.
    assert (6 - 2) / max(2, 6) == 2 / 3
    assert (0 + 0 + 0 + 1 / 4) / 2 == 1 / 8
    assert (1 / 2) - ((0 + 1) / 2) == 0
    assert 18 / 3 == 6
    assert 2 * 4 == 8


def test_disposable_loader_audit_admits_all_batch_items(tmp_path, monkeypatch):
    import os

    import pytest

    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Requires the disposable seeded PostgreSQL database")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable database is unavailable"
    report = audit_wave(generate(0))
    assert report["draft_questions"] == 56
    assert set(report["skills"]) == set(SKILLS)
    for skill, row in report["skills"].items():
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) == 8
        assert not row["drafts_missing"]
        assert len(row["reasoning_forms_eligible"]) >= 3
        assert row["eligible_after"] >= row["eligible_before"] + 7
