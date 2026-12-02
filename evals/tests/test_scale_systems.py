"""Determinism, independent key checks, and real planner admission for systems MCQs."""

import os
from collections import Counter

import pytest

from evals.learning_loop.scale_systems import FORMS, SKILLS, generate


def _key(row):
    return row["options"]["ABCD".index(row["answer"])]


def test_shape_seeded_identity_forms_and_distinct_stems():
    first = generate(0)
    assert set(first) == {"common", "cs"}
    assert {graph: len(rows) for graph, rows in first.items()} == {"common": 48, "cs": 24}
    assert first == generate(0)
    assert first != generate(1)
    all_rows = [row for rows in first.values() for row in rows]
    assert len(all_rows) == 72
    assert len({row["id"] for row in all_rows}) == 72
    assert len({row["question_text"] for row in all_rows}) == 72
    for skill in SKILLS:
        rows = [row for row in all_rows if row["tests"][0]["skill"] == skill]
        assert len(rows) == 12
        assert Counter(row["reasoning_form"] for row in rows) == Counter(
            {f"{skill}_{form}": 3 for form in FORMS[skill]}
        )
        assert len({row["question_text"] for row in rows}) == 12
    for row in all_rows:
        assert row["id"].startswith("g_scale_systems_") and "_s0_" in row["id"]
        assert row["format"] == "mcq" and row["answer"] in "ABCD"
        assert len(row["options"]) == 4 and len(set(row["options"])) == 4
        assert _key(row) and row["solution"]
        wrong = set(row["options"]) - {_key(row)}
        assert set(row["wrong_answer_explanations"]) == wrong
        assert all(len(text) > 30 for text in row["wrong_answer_explanations"].values())
        assert row["tests"] == [{"skill": row["tests"][0]["skill"], "w": 1.0}]
        assert row["provenance"]["kind"] == "original" and not row["needs_figure"]


def test_independent_pinned_key_traces_for_all_templates():
    groups = generate(0)
    # Hand-computed expected outcomes are independent of the generator's key selection.
    for skill, expected in {
        "c_file_open_close": ["r", "a", "w", "Call fclose once and stop using the stream."],
        "c_file_text_io": [
            '"%d %.1f\\n"',
            "fgets(buf, sizeof buf, fp)",
            "It writes text to fp and adds no newline.",
            'while (fscanf(fp, "%d", &x) == 1)',
        ],
        "c_error_handling": [
            "Handle the failure and do not use the stream.",
            "Close the opened stream, then return an error.",
            "Stop and report malformed or incomplete input.",
            "Check fp != NULL, then write; otherwise handle the error.",
        ],
        "c_string_char_arrays": ["1", "Yes: source characters plus one terminator fit.", "2", "c"],
        "computer_registers": [
            "IR=LOAD 240; PC=105",
            "MDR first receives 8; then AC receives 8.",
            "308",
            "MAR=401; MDR=10.",
        ],
        "thread_synchronization": [
            "Lock mutex; read x; write x+1; unlock mutex.",
            "while (!ready_1) pthread_cond_wait(&cv, &m);",
            "Both predicate update and check-to-wait use the same mutex.",
            "After the complete read-modify-write operation.",
        ],
    }.items():
        for form_index, value in enumerate(expected):
            row = next(
                r for r in groups[SKILLS[skill]] if r["id"] == f"g_scale_systems_{skill}_s0_{form_index * 3 + 1:02d}"
            )
            assert _key(row) == value


def test_nonzero_seeds_preserve_computed_invariants():
    for seed in (1, 7, 29, 101):
        groups = generate(seed)
        rows = [row for values in groups.values() for row in values]
        assert len({row["question_text"] for row in rows}) == 72
        for row in rows:
            key = _key(row)
            assert key not in row["wrong_answer_explanations"]
            if row["tests"][0]["skill"] == "c_string_char_arrays" and "strlen" in row["question_text"]:
                size = int(row["question_text"].split("char s[")[1].split("]")[0])
                assert int(key) == size - 2  # initializer has size-2 payload bytes.
            if row["tests"][0]["skill"] == "computer_registers" and "After fetch" in row["question_text"]:
                pc = int(row["question_text"].split("PC=")[1].split(";")[0])
                assert key == f"IR=LOAD 240; PC={pc + 4}"


def test_disposable_loader_audit_admits_all_drafts():
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable PostgreSQL variables to run the draft staging check")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    assert meta._ensure_env_and_db()
    report = audit_wave(generate(0))
    assert report["draft_questions"] == 72
    for skill in SKILLS:
        row = report["skills"][skill]
        assert row["drafts_eligible"] + len(row["drafts_as_exercise"]) == 12
        assert row["drafts_missing"] == []
        assert len(row["reasoning_forms_eligible"]) >= 3
        assert row["eligible_after"] >= 9
