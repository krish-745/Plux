"""Quality and disposable-loader checks for the next-systems question batch."""

from __future__ import annotations

import os
from collections import Counter

import pytest

from evals.learning_loop.scale_next_systems import FORMS, SKILLS, generate


def test_shape_distinct_stems_keys_forms_and_replay():
    groups = generate(0)
    assert list(groups) == list(SKILLS)
    assert sum(map(len, groups.values())) == 56
    assert generate(0) == generate(0)
    assert generate(0) != generate(1)
    all_ids, all_stems = set(), set()
    for skill, rows in groups.items():
        assert len(rows) == 8
        assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 2 for form in FORMS})
        for row in rows:
            assert row["id"].startswith(f"g_scale_next_systems_{skill}_")
            assert row["id"] not in all_ids
            all_ids.add(row["id"])
            assert row["question_text"] not in all_stems
            all_stems.add(row["question_text"])
            assert row["format"] == "mcq" and row["answer"] in "ABCD"
            assert len(row["options"]) == 4 and len(set(row["options"])) == 4
            assert row["options"]["ABCD".index(row["answer"])] in row["options"]
            assert row["solution"] and row["tests"] == [{"skill": skill, "w": 1.0}]
            assert row["provenance"]["kind"] == "original" and not row["needs_figure"]


def test_all_candidates_have_fixed_independent_answer_pins():
    # The source table pins each correct value independently of option shuffling.
    from evals.learning_loop.scale_next_systems import _ITEMS

    rows = generate(29)
    assert set(_ITEMS) == set(SKILLS)
    for skill in SKILLS:
        for slot, (_, options, answer_index, explanation) in enumerate(_ITEMS[skill]):
            item = rows[skill][slot]
            assert item["options"]["ABCD".index(item["answer"])] == options[answer_index]
            assert explanation in item["solution"]
            assert all(option != options[answer_index] for i, option in enumerate(options) if i != answer_index)


def test_networking_items_are_textbook_local_and_layer_correct():
    items = generate(0)["osi_tcpip_layers"] + generate(0)["socket_programming"]
    assert any(
        "localhost" in item["question_text"].lower() or "loopback" in item["question_text"].lower() for item in items
    )
    for item in items:
        text = item["question_text"].lower()
        assert not any(term in text for term in ("exploit", "scan", "internet host", "remote target"))
    # Independent protocol facts pin the intended distinctions.
    assert "TCP is a transport-layer protocol" in generate(0)["osi_tcpip_layers"][0]["solution"]
    assert "UDP does not guarantee delivery or ordering" in generate(0)["socket_programming"][1]["solution"]


def test_disposable_loader_audit_admits_batch_as_exercises_or_eligible(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable P1_TEST_DB_ADMIN and funda_test_ P1_TEST_DB")
    from evals.learning_loop.question_wave import audit_wave
    from evals.metamorphic import run as meta

    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = audit_wave(
        {
            "cs": [item for skill, rows in generate(0).items() if skill != "c_free_and_leaks" for item in rows],
            "common": generate(0)["c_free_and_leaks"],
        }
    )
    assert report["draft_questions"] == 56
    assert set(report["skills"]) == set(SKILLS)
    for skill, result in report["skills"].items():
        assert result["drafts_eligible"] + len(result["drafts_as_exercise"]) >= 7, (skill, result)
        assert len(result["reasoning_forms_eligible"]) >= 3
