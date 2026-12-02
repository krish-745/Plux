"""Focused schema, determinism, and independent-simulation checks."""

import json
from collections import Counter

from evals.learning_loop.process_questions import (
    FAMILY,
    FORMS,
    SOURCE_PATH,
    _check_event_trace,
    _check_program_case,
    _check_progress,
    _event_case,
    _program_case,
    _progress_case,
    _simulate_event_trace,
    _simulate_progress,
    _snapshot_text,
    _solve_program_case,
    candidate,
    generate,
    jsonl_bytes,
)


def _key_text(item):
    return item["options"][ord(item["answer"]) - ord("A")]


def test_default_form_has_twelve_distinct_well_tagged_candidates():
    items = generate()

    assert len(items) == 12
    assert len({item["id"] for item in items}) == 12
    assert len({item["form_id"] for item in items}) == 12
    assert Counter(item["reasoning_form"] for item in items) == Counter({form: 4 for form in FORMS})
    for item in items:
        assert item["family"] == FAMILY
        assert item["graph"] == "cs"
        assert item["format"] == "mcq"
        assert len(item["options"]) == 4
        assert len(set(item["options"])) == 4
        assert item["answer"] in "ABCD"
        assert item["solution"]
        assert item["tests"] == [{"skill": "process_concept", "w": 1.0}]
        assert item["needs_figure"] is False
        assert len(item["distractor_reasons"]) == 4
        assert item["distractor_reasons"][ord(item["answer"]) - ord("A")] == ""
        assert item["source"]["path"] == SOURCE_PATH
        assert item["source"]["seed"] >= 0
        assert item["source"]["reasoning_form"] == item["reasoning_form"]
        assert item["source"]["variant_id"].endswith(f"#{item['source']['seed']}")


def test_versioned_seed_serializes_to_identical_bytes():
    assert generate(0) == generate(0)
    assert jsonl_bytes(0) == jsonl_bytes(0)
    assert jsonl_bytes(0) != jsonl_bytes(1)
    assert jsonl_bytes(0).endswith(b"\n")
    assert all(
        json.loads(line)
        for line in jsonl_bytes(0).decode("utf-8").splitlines()
    )


def test_independent_solve_checks_cover_one_thousand_cases_per_form():
    for seed in range(1000):
        program = _program_case(seed)
        conclusion = _solve_program_case(program)
        assert conclusion == "distinct_processes_same_program"
        assert _check_program_case(program, conclusion)
        assert _key_text(candidate(FORMS[0], seed)).startswith(
            "They are distinct process instances running the same program;"
        )

        trace = _event_case(seed)
        state, _ = _simulate_event_trace(trace["events"])
        assert _check_event_trace(trace["events"], state)
        assert _key_text(candidate(FORMS[1], seed)).startswith(f"{state} — ")

        progress = _progress_case(seed)
        snapshot = _simulate_progress(progress)
        assert _check_progress(progress, snapshot)
        assert _key_text(candidate(FORMS[2], seed)) == _snapshot_text(
            progress["pid_a"], progress["pid_b"], snapshot
        )


def test_candidates_reject_unknown_forms_and_non_integer_seeds():
    try:
        candidate("not_a_process_form", 0)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown forms should be rejected")

    for seed in (True, 1.5, "1"):
        try:
            generate(seed)
        except TypeError:
            pass
        else:
            raise AssertionError(f"non-integer seed {seed!r} should be rejected")


def test_twenty_pinned_seed_keys():
    pinned = {
        ("shared_program_identity", 0): "B",
        ("shared_program_identity", 1): "B",
        ("shared_program_identity", 2): "C",
        ("shared_program_identity", 3): "B",
        ("shared_program_identity", 4): "A",
        ("shared_program_identity", 5): "C",
        ("shared_program_identity", 6): "C",
        ("event_state_classification", 0): "A",
        ("event_state_classification", 1): "A",
        ("event_state_classification", 2): "B",
        ("event_state_classification", 3): "D",
        ("event_state_classification", 4): "A",
        ("event_state_classification", 5): "D",
        ("event_state_classification", 6): "C",
        ("per_process_progress", 0): "B",
        ("per_process_progress", 1): "D",
        ("per_process_progress", 2): "A",
        ("per_process_progress", 3): "C",
        ("per_process_progress", 4): "C",
        ("per_process_progress", 5): "A",
    }
    assert len(pinned) == 20
    assert {
        key: candidate(*key)["answer"]
        for key in pinned
    } == pinned
