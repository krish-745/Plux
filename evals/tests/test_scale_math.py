"""Contract, seeded-key and disposable-loader checks for the scale maths batch."""

import os
from collections import Counter

import pytest

from evals.learning_loop.question_wave import audit_wave
from evals.learning_loop.scale_math import FORMS, SKILLS, generate
from evals.metamorphic import run as meta


def _key(row):
    return row["options"]["ABCD".index(row["answer"])]


def test_shape_seed_and_exact_skill_graph_mapping():
    groups = generate(0)
    assert set(groups) == {"common", "cs"}
    assert sum(map(len, groups.values())) == 72
    rows = [row for values in groups.values() for row in values]
    assert rows == [row for values in generate(0).values() for row in values]
    assert rows != [row for values in generate(1).values() for row in values]
    assert len({row["id"] for row in rows}) == 72
    assert len({row["question_text"] for row in rows}) == 72
    by_skill = {skill: [r for r in rows if r["tests"][0]["skill"] == skill] for skill in SKILLS}
    assert {skill: len(items) for skill, items in by_skill.items()} == {skill: 12 for skill in SKILLS}
    for skill, items in by_skill.items():
        assert Counter(row["reasoning_form"] for row in items) == Counter({f"{skill}_{form}": 3 for form in FORMS})
        for row in items:
            assert row["id"].startswith(f"g_scale_math_{skill}_")
            assert row["format"] == "mcq" and row["answer"] in "ABCD"
            assert len(row["options"]) == len(set(row["options"])) == 4
            assert row["solution"] and row["option_explanations"]
            assert set(row["option_explanations"]) == set("ABCD")
            assert row["option_explanations"][row["answer"]] == row["solution"]
            assert row["tests"] == [{"skill": skill, "w": 1.0}]
            assert row["provenance"]["kind"] == "original" and row["provenance"]["quote"] is False
            assert row["needs_figure"] is False


def test_reference_pins_and_multiseed_key_option_integrity():
    rows = [row for values in generate(23).values() for row in values]
    pins = {
        ("jacobians", "01"): "3",
        ("jacobians", "04"): "3",
        ("jacobians", "07"): "2",
        ("jacobians", "10"): "1/3",
        ("homogeneous_constant_coeff", "01"): "r^2+(-1)r-2=0",
        ("homogeneous_constant_coeff", "04"): "C1 e^(2x) + C2 e^(-1x)",
        ("homogeneous_constant_coeff", "07"): "C1 e^(2x)+C2 x e^(2x)",
        ("homogeneous_constant_coeff", "10"): "r^2+4=0",
        ("ode_systems", "01"): "lambda=3 and lambda=-1",
        ("ode_systems", "04"): "(C1 e^(3t), C2 e^(-1t))",
        ("ode_systems", "07"): "coupled; eigenvalues are 0 and 4",
        ("ode_systems", "10"): "one mode grows and one decays",
        ("continuity_one_var", "01"): "8",
        ("continuity_one_var", "04"): "continuous at 0",
        ("continuity_one_var", "07"): "discontinuous at 0",
        ("continuity_one_var", "10"): "6",
        ("partial_orders", "01"): "reflexive, antisymmetric, transitive",
        ("partial_orders", "04"): "4",
        ("partial_orders", "07"): "a chain",
        ("partial_orders", "10"): "(2,4)",
        ("naive_bayes_ai", "01"): "P(C)·P(x1|C)·P(x2|C)",
        ("naive_bayes_ai", "04"): "class B",
        ("naive_bayes_ai", "07"): "smooth the zero count",
        ("naive_bayes_ai", "10"): "conditional independence given the class",
    }
    assert {
        (r["tests"][0]["skill"], r["id"].rsplit("_", 1)[-1]): _key(r)
        for r in rows
        if r["id"].rsplit("_", 1)[-1] in {"01", "04", "07", "10"}
    } == pins

    for seed in range(40):
        all_rows = [row for values in generate(seed).values() for row in values]
        assert len({row["question_text"] for row in all_rows}) == 72
        for row in all_rows:
            answer = _key(row)
            assert row["options"].count(answer) == 1
            assert all(
                row["option_explanations"]["ABCD"[i]].strip()
                for i, choice in enumerate(row["options"])
                if choice != answer
            )
            assert all(row["options"][i] != row["options"][j] for i in range(4) for j in range(i + 1, 4))


def test_disposable_loader_admits_candidate_batch():
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable PostgreSQL variables to run the draft staging check")
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = audit_wave(generate(0))
    assert report["draft_questions"] == 72
    assert set(report["skills"]) == set(SKILLS)
    for skill, row in report["skills"].items():
        assert row["drafts_missing"] == []
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) == 12
        assert len(row["reasoning_forms_eligible"]) >= 3
        assert row["eligible_after"] >= row["eligible_before"] + 9
