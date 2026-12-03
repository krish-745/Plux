"""Replay real prerequisite checks on the three fixed development profiles."""

import json
import os
from threading import local

import pytest

from evals.learning_loop.prerequisite_sequence import FIRST, SECOND, compare_sequence
from evals.metamorphic import run as meta
from prototype.api import db, engine, kg_read, llm


EXPECTED = {
    "C005": (720, 9, 9),
    "C031": (480, 8, 8),
    "N08": (360, 2, 3),
}
REMAINING_GATES = {
    "exceptions": ["c_error_handling"],
    "oop_file_io": ["c_error_handling", "c_file_text_io"],
    "oop_multithreading": ["thread_synchronization"],
}


def test_paired_second_prerequisite(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and funda_test_ database")
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("P1_PRESET", "d019")
    monkeypatch.setenv("P1_KG_FROM_PG", "1")
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    monkeypatch.setattr(db, "_local", local())
    monkeypatch.setattr(engine, "_world", None)
    monkeypatch.setattr(kg_read, "_ROWS", None)
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(llm, "_preflight", None)
    try:
        assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
        db.ensure_ready()
        report = compare_sequence()
    finally:
        if connection := getattr(db._local, "conn", None):
            connection.close()
    (tmp_path / "prerequisite-sequence.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8",
    )

    assert report["staged_questions"] == 638
    assert report["eligible_second_quizzes"] == 10
    assert report["t3_unlock"] == "routine"
    assert report["cases"].keys() == EXPECTED.keys()
    for sid, (budget, stock_count, targeted_count) in EXPECTED.items():
        case = report["cases"][sid]
        first = case["first_check"]
        control = case["first_only"]
        assert case["intake"]["goal"] == "GOAL_SDE"
        assert len(case["intake"]["offered_second_quizzes"]) == 3
        assert len(control["dependents"]) == 13
        assert first["result"]["final"]["proven"]
        assert first["result"]["submitted"] == 9
        assert control["event_count"] == case["intake"]["event_count"] + 9
        assert not control["proven"][SECOND]
        assert all(SECOND in dependent["waiting_on"] for dependent in control["dependents"].values())
        assert not control["scheduled_dependents"]

        stock, targeted = case["stock_second"], case["targeted_second"]
        for arm, proven, count in ((stock, False, stock_count), (targeted, True, targeted_count)):
            assert arm["before"] == control
            assert arm["after"]["proven"][FIRST]
            assert arm["after"]["proven"][SECOND] == arm["check"]["result"]["final"]["proven"] == proven
            assert arm["after"]["event_count"] == control["event_count"] + arm["check"]["attempts"]
            assert len(arm["after"]["scheduled_dependents"]) == count
            assert {
                skill: row["waiting_on"] for skill, row in arm["after"]["dependents"].items() if row["waiting_on"]
            } == REMAINING_GATES
            assert len(arm["check"]["result"]["original_holds_cleared_before_proof"]) == 13
        assert stock["check"]["attempts"] == 4
        assert stock["check"]["result"]["outcome"] == "no_fresh_proof_eligible_quiz_offered"
        assert any(
            offer["rejections"] == ["untrusted", "ungradable"]
            for offer in stock["check"]["result"]["rounds"][-1]["offered"]
        )
        assert targeted["check"]["attempts"] == 9
        assert stock["after"]["scheduled_dependents"].keys() <= targeted["after"]["scheduled_dependents"].keys()
        for skill, dependent in control["dependents"].items():
            assert SECOND in dependent["unproven_prerequisites"]
            assert SECOND in stock["after"]["dependents"][skill]["unproven_prerequisites"]
            assert SECOND not in targeted["after"]["dependents"][skill]["unproven_prerequisites"]

        snapshots = [case["intake"], control, stock["after"], targeted["after"]]
        for snapshot in snapshots:
            assert snapshot["fixed_inputs"]
            assert snapshot["budget_minutes"] == budget
            assert snapshot["planned_minutes"] <= budget
            assert not snapshot["violations"]
            assert all(not snapshot["dependents"][skill]["t3_gates"] for skill in snapshot["scheduled_dependents"])
        for topic, check in ((FIRST, first), (SECOND, stock["check"]), (SECOND, targeted["check"])):
            result, events = check["result"], check["events"]
            assert result["error"] is None
            assert len({event["item_id"] for event in events}) == result["submitted"] == len(events)
            assert [event["item_id"] for event in events] == [answer["item_id"] for answer in result["answers"]]
            assert all(event["topic"] == topic and event["attempts"] == 1 and event["score"] == 100 for event in events)
            assert all(
                all(event["proof"][field] for field in ("eligible", "unseen", "strong"))
                for event in events
            )
