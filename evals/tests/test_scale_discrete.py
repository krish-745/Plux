"""Seeded shape, independent key checks, and disposable admission for discrete items."""
from __future__ import annotations

import os
import re
from collections import Counter
from hashlib import sha256

import pytest

from evals.learning_loop.scale_discrete import FORMS, SKILLS, _BUILDERS, _SKILL_ORDER, generate


def _correct(row):
    return row["options"]["ABCD".index(row["answer"])]


def _regex_fullmatch(pattern: str, word: str) -> bool:
    """Independent finite checker for the literal/union/star patterns in this batch."""
    pattern = "" if pattern == "ε" else pattern
    word = "" if word == "ε" else word
    return re.fullmatch(pattern, word) is not None


def test_shape_seeded_identity_options_and_forms_across_seeds():
    for seed in range(20):
        groups = generate(seed)
        assert groups == generate(seed)
        assert sum(map(len, groups.values())) == 72
        assert set(groups) == {"common", "cs"}
        all_rows = [item for items in groups.values() for item in items]
        assert len({item["id"] for item in all_rows}) == 72
        assert len({item["question_text"] for item in all_rows}) == 72
        by_skill = {skill: [] for skill in SKILLS}
        for row in all_rows:
            assert row["id"].startswith("g_scale_discrete_")
            assert row["format"] == "mcq"
            assert isinstance(row["question_text"], str) and len(row["question_text"].strip()) >= 35
            assert len(row["options"]) == len(set(row["options"])) == 4
            assert all(isinstance(option, str) and len(option.strip()) >= 12 for option in row["options"])
            assert row["answer"] in "ABCD"
            assert _correct(row)
            assert row["solution"].strip()
            assert row["needs_figure"] is False
            assert row["provenance"]["kind"] == "original" and row["provenance"]["quote"] is False
            tag = row["tests"][0]
            assert tag["w"] == 1.0
            by_skill[tag["skill"]].append(row)
            wrong_keys = set("ABCD") - {row["answer"]}
            assert set(row["distractor_explanations"]) == wrong_keys
            assert all(len(text.strip()) >= 25 for text in row["distractor_explanations"].values())
            assert all(not re.search(r"\{(?:m|degree|name|variant|seed|n)\}", text) for text in row["distractor_explanations"].values())
        assert set(by_skill) == set(SKILLS)
        for skill, rows in by_skill.items():
            assert len(rows) == 12
            assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 3 for form in FORMS[skill]})

    assert generate(0) != generate(1)


def test_all_slots_have_fixed_checked_keys_and_no_placeholder_or_duplicate_choices():
    for seed in range(20):
        for skill in SKILLS:
            rows = [
                row
                for group in generate(seed).values()
                for row in group
                if row["tests"][0]["skill"] == skill
            ]
            for row in rows:
                form_index = FORMS[skill].index(row["reasoning_form"])
                variant = int(row["id"].rsplit("v", 1)[1]) - 1
                digest = sha256(f"scale-discrete-v1:{seed}:{skill}:{form_index}:{variant}".encode("utf-8")).digest()
                nonce = int.from_bytes(digest[:4], "big")
                stem, pin, wrong, solution, checked = _BUILDERS[_SKILL_ORDER.index(skill)](form_index, variant, nonce)
                assert checked, row["id"]
                assert row["question_text"] == stem
                assert _correct(row) == pin
                assert row["solution"] == solution
                assert set(row["distractor_explanations"].values()) == {why for _, why in wrong}
                assert all(not re.search(r"\{(?:m|degree|name|variant|seed|n)\}", option) for option in row["options"])


def test_regex_membership_and_distinguishing_witnesses_are_finite_checked():
    rows = [row for row in generate(19)["cs"] if row["tests"][0]["skill"] == "regex_automata_equivalence"]
    membership = [row for row in rows if row["reasoning_form"] == "regex_membership"]
    assert len(membership) == 3
    for row in membership:
        match = re.search(r"word `([^`]+)` belong.*language denoted by `([^`]+)`", row["question_text"])
        assert match
        word, pattern = match.groups()
        assert _correct(row) == f"Yes; `{word}` matches `{pattern}`." if _regex_fullmatch(pattern, word) else f"No; `{word}` does not match `{pattern}`."
    witnesses = [row for row in rows if row["reasoning_form"] == "distinguishing_string"]
    assert len(witnesses) == 3
    for row in witnesses:
        match = re.search(r"whether `([^`]+)` and `([^`]+)` denote.*witness `([^`]+)`", row["question_text"])
        assert match
        first, second, witness = match.groups()
        assert _regex_fullmatch(first, witness) != _regex_fullmatch(second, witness)
        assert _correct(row) == f"`{witness}` distinguishes them: it belongs to one language and not the other."


def test_relation_properties_and_residue_classes_have_independent_finite_checks():
    rows = [row for row in generate(7)["cs"] if row["tests"][0]["skill"] == "equivalence_relations"]
    relation_rows = [row for row in rows if row["reasoning_form"] == "relation_properties"]
    domain = range(-3, 4)
    rules = (
        lambda x, y: (x - y) % 3 == 0,
        lambda x, y: x == y,
        lambda x, y: x <= y,
    )
    for row in relation_rows:
        variant = int(row["id"].rsplit("v", 1)[1]) - 1
        relation = rules[variant]
        reflexive = all(relation(x, x) for x in domain)
        symmetric = all(not relation(x, y) or relation(y, x) for x in domain for y in domain)
        transitive = all(not (relation(x, y) and relation(y, z)) or relation(x, z) for x in domain for y in domain for z in domain)
        is_equivalence = reflexive and symmetric and transitive
        assert is_equivalence is (variant < 2)
        assert _correct(row).startswith(f"It {'is' if is_equivalence else 'is not'} an equivalence relation:")

    quotient_rows = [row for row in rows if row["reasoning_form"] == "partition_classes"]
    for row in quotient_rows:
        modulus = int(row["id"].rsplit("v", 1)[1]) + 1
        representatives = {x % modulus for x in range(-20, 21)}
        assert representatives == set(range(modulus))
        assert f"There are {modulus} classes" in _correct(row)

    counterexamples = [row for row in rows if row["reasoning_form"] == "relation_counterexample"]
    pairs = ((1, 2), (2, 5), (3, 7))
    for row in counterexamples:
        left, right = pairs[int(row["id"].rsplit("v", 1)[1]) - 1]
        assert left < right and not right < left
        assert f"{left}R{right} holds" in _correct(row)


def test_parse_tree_and_theta_fixed_witnesses():
    rows = [row for row in generate(3)["cs"] if row["tests"][0]["skill"] == "parse_trees_ambiguity"]
    for row in rows:
        if row["reasoning_form"] == "parse_ambiguity":
            assert "(id" in row["solution"] and ")" in row["solution"]
            assert _correct(row).startswith("It is ambiguous:")
        elif row["reasoning_form"] == "parse_associativity":
            assert "left-associative" in row["solution"]
            assert "groups the first two operands" in _correct(row)
        elif row["reasoning_form"] == "parse_precedence":
            assert "higher-precedence" in row["solution"]
            assert _correct(row).startswith("The higher-precedence operation")

    theta = [row for row in generate(13)["common"] if row["tests"][0]["skill"] == "big_theta"]
    for row in theta:
        if row["reasoning_form"] == "constant_witness":
            assert "c₁n² ≤" in _correct(row) and "c₂n²" in _correct(row)
        elif row["reasoning_form"] == "theta_definition":
            assert "Θ(n²)" in _correct(row)
            assert "n≥1" in row["solution"]


def test_disposable_loader_admits_the_72_skill_mapped_questions(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for discrete candidate admission")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = audit_wave(generate(23))
    assert report["draft_questions"] == 72
    assert set(report["skills"]) == set(SKILLS)
    for skill, row in report["skills"].items():
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) >= 9, skill
        assert len(row["reasoning_forms_eligible"]) >= 3, skill
        assert not row["drafts_missing"], skill
