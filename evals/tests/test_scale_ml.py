import os
from collections import Counter

import pytest

from evals.learning_loop.scale_ml import FORMS, SKILLS, generate


def _key(row):
    return row["options"]["ABCD".index(row["answer"])]


def test_batch_shape_identity_and_independent_rendered_pins():
    rows = generate(0)["cs"]
    assert len(rows) == 72 and rows == generate(0)["cs"] and rows != generate(9)["cs"]
    assert len({row["id"] for row in rows}) == 72
    assert len({row["question_text"].casefold() for row in rows}) == 72
    for skill in SKILLS:
        subset = [row for row in rows if row["tests"] == [{"skill": skill, "w": 1.0}]]
        assert len(subset) == 12
        assert Counter(row["reasoning_form"] for row in subset) == Counter({f"{skill}__{form}": 3 for form in FORMS})
    for row in rows:
        assert row["id"].startswith("g_scale_ml_")
        assert row["format"] == "mcq" and row["answer"] in "ABCD"
        assert len(row["options"]) == len(set(row["options"])) == 4
        assert _key(row)
        assert row["solution"] and len(row["distractor_reasons"]) == 4
        assert row["needs_figure"] is False
        assert row["provenance"]["kind"] == "original_eval_only"


def test_fixed_reference_keys_and_multiple_seed_outputs():
    expected = {
        ("attention_intro", "calculate"): "1/4, 3/4",
        ("attention_intro", "select"): "7.00",
        ("attention_intro", "counterfactual"): "0.414, 0.586",
        ("attention_intro", "diagnose"): "they must sum to one",
        ("feature_selection", "calculate"): "A",
        ("feature_selection", "select"): "1",
        ("feature_selection", "counterfactual"): "B",
        ("feature_selection", "diagnose"): "test-set information leaks into feature selection",
        ("decision_tree_id3", "calculate"): "1.000",
        ("decision_tree_id3", "select"): "X",
        ("decision_tree_id3", "counterfactual"): "it stays the same",
        ("decision_tree_id3", "diagnose"): "X",
        ("train_test_split_cv", "calculate"): "5",
        ("train_test_split_cv", "select"): "24",
        ("train_test_split_cv", "counterfactual"): "a separate test set used once after selection",
        ("train_test_split_cv", "diagnose"): "validation-fold statistics leak into preprocessing",
        ("cnn_intro", "calculate"): "126",
        ("cnn_intro", "select"): "185",
        ("cnn_intro", "counterfactual"): "increases by 2",
        ("cnn_intro", "diagnose"): "the same local kernel weights are shared across positions",
        ("softmax_multiclass", "calculate"): "0.844",
        ("softmax_multiclass", "select"): "class 2",
        ("softmax_multiclass", "counterfactual"): "it is unchanged",
        ("softmax_multiclass", "diagnose"): "0.170",
    }
    rows = generate(4)["cs"]
    first_by_form = {
        (r["tests"][0]["skill"], r["reasoning_form"].split("__")[1]): r for r in rows if r["id"].endswith("_01")
    }
    assert {key: _key(row) for key, row in first_by_form.items()} == expected
    for seed in range(1, 10):
        generated = generate(seed)["cs"]
        assert generated == generate(seed)["cs"]
        assert len({row["question_text"] for row in generated}) == 72


def test_all_candidates_pass_shape_and_grading_checks():
    from kg.gates.g1_shape import check as g1
    from prototype.api.grading import parse_key

    groups = generate(31)
    assert set(groups) == {"cs"}
    for row in groups["cs"]:
        assert not g1({**row, "kind": "question"}, row)
        assert parse_key("mcq", row["answer"], row["options"]).gradable


def test_all_candidates_pass_disposable_loader_audit():
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for ML candidate admission")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    assert meta._ensure_env_and_db()
    report = audit_wave(generate(31))
    assert report["draft_questions"] == 72
    assert set(report["skills"]) == set(SKILLS)
    for skill, result in report["skills"].items():
        assert result["drafts_eligible"] + len(result["drafts_as_exercise"]) == 12
        assert not result["drafts_missing"]
        assert len(result["reasoning_forms_eligible"]) >= 3
        assert result["drafts_eligible"] >= 9
