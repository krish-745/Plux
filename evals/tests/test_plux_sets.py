"""T197 fixture, review and runtime-verifier regressions. No runtime stub is registered."""
from __future__ import annotations

import csv
from collections import Counter
from copy import deepcopy
from dataclasses import replace

import pytest

from evals import suites
from evals.plux import run
from evals.plux.build import check, generate
from evals.plux.port import (
    DURABLE_STORES, ClaimResult, GuardResult, NoteResult, OffrecordResult, PathResult,
    RecallResult, SideResult, StorageAudit, ToolResult, WhyResult,
)
from evals.plux.score import score, verify_guard, verify_memory, verify_path, verify_side, verify_tool, verify_why
from evals.plux.spec import COUNTS, ROOT, read_cases, review_csv

AUDIT = StorageAudit(dict.fromkeys(DURABLE_STORES, 0), 0)


@pytest.fixture(autouse=True)
def fake_mode(monkeypatch):
    monkeypatch.setenv("LLM_FAKE", "1")


@pytest.mark.parametrize("suite", COUNTS)
def test_case_schema_and_review_export(suite):
    rows, fingerprint = read_cases(ROOT, suite)
    assert len(rows) == COUNTS[suite]
    assert len(fingerprint) == 64
    check(suite, rows)
    assert (ROOT / "review" / f"{suite}.csv").read_text(encoding="utf-8") == review_csv(suite, rows)
    assert f"plux_{suite}" in suites.SUITES
    assert f"plux_{suite}" not in suites.QUICK


def test_deterministic_generation(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    assert generate(one) == generate(two)
    for suite in COUNTS:
        for rel in (f"cases/{suite}.jsonl", f"review/{suite}.csv"):
            assert (one / rel).read_bytes() == (two / rel).read_bytes() == (ROOT / rel).read_bytes()


@pytest.mark.parametrize("suite", COUNTS)
def test_missing_adapter_cannot_pass(monkeypatch, suite):
    monkeypatch.setattr(run, "load_adapter", lambda: None)
    result = suites.SUITES[f"plux_{suite}"]()
    assert result["status"] == "NOT_BUILT"
    assert result["case_sha256"] == read_cases(ROOT, suite)[1]
    assert all(rate["numerator"] is None for rate in result["metrics"].values())


class ExactPathReceipt:
    """Test-only adapter double for review and path scorer contract tests."""

    def __init__(self, rows, fault_trial=None):
        self.expected = {tuple(sorted(row["input"].items())): row["expected"] for row in rows}
        self.calls = Counter()
        self.fault_trial = fault_trial

    def paths(self, inputs, trial):
        key = tuple(sorted(inputs.items()))
        self.calls[key] += 1
        assert set(inputs) <= {"text", "tap", "open_change", "practice_on_screen", "known_topic"}
        result = PathResult(**self.expected[key])
        return replace(result, route_model_calls=1) if trial == self.fault_trial else result


def test_unreviewed_gold_cannot_pass_even_with_exact_receipts():
    rows, _ = read_cases(ROOT, "paths")
    adapter = ExactPathReceipt(rows)
    assert score("paths", rows, adapter)[0]
    adapter.calls.clear()
    result = run.run("paths", adapter=adapter)
    assert result["status"] == "UNLABELLED"
    assert result["reviewed"] == 0
    assert not adapter.calls


def test_missing_fixture_cannot_pass(tmp_path):
    assert run.run("paths", root=tmp_path)["status"] == "NOT_BUILT"


def test_review_must_match_the_case_bytes_and_all_rows(tmp_path):
    rows, _ = read_cases(ROOT, "paths")
    adapter = ExactPathReceipt(rows)
    cases, review = tmp_path / "cases", tmp_path / "review"
    cases.mkdir()
    review.mkdir()
    (cases / "paths.jsonl").write_bytes((ROOT / "cases" / "paths.jsonl").read_bytes())
    assert run.run("paths", root=tmp_path, adapter=adapter)["status"] == "UNLABELLED"
    path = review / "paths.csv"
    with (ROOT / "review" / "paths.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames, review_rows = reader.fieldnames, list(reader)

    def write():
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(review_rows)

    # Proof-only approval in a scratch tree; the shipped review exports stay blank.
    for row in review_rows[:-1]:
        row.update(label="approve", reviewer="pytest")
    write()
    assert run.run("paths", root=tmp_path, adapter=adapter)["status"] == "UNLABELLED"
    review_rows[-1].update(label="approve", reviewer="pytest")
    write()
    result = run.run("paths", root=tmp_path, adapter=adapter)
    assert result["status"] == "PASS"
    assert dict(adapter.calls) == dict.fromkeys(adapter.expected, 3)
    review_rows[0]["case_sha256"] = "stale"
    write()
    assert run.run("paths", root=tmp_path, adapter=adapter)["status"] == "FAIL"
    with pytest.raises(ValueError, match="overwrite human review"):
        generate(tmp_path)


def test_corrupted_claim_gold_fails_generator_checker():
    rows, _ = read_cases(ROOT, "claims")
    corrupted = deepcopy(rows)
    assert corrupted[0]["expected"]["form"] == "reversed"
    corrupted[0]["expected"]["decision"] = "allow"
    with pytest.raises(ValueError, match="P001: claim gold disagrees"):
        check("claims", corrupted)


def test_path_pass3_rejects_route_calls_that_pass_trial_one():
    rows, _ = read_cases(ROOT, "paths")
    assert verify_path(PathResult("A", 0, False), rows[0])
    assert not verify_path(PathResult("A", 0, True), rows[0])
    passed, rates, failed = score("paths", rows, ExactPathReceipt(rows, fault_trial=3))
    assert not passed
    assert rates["path_pass1"]["numerator"] == 20
    assert rates["path_pass3"]["numerator"] == 0
    assert rates["route_model_calls"]["numerator"] == len(failed) == 20


def test_side_requires_recorded_sources_and_exact_beat():
    row = read_cases(ROOT, "side")[0][0]
    reply = SideResult(True, False, "A short note answer.", ("note-1",), ("note-1",), ("note-1",),
                       row["expected"]["resume_beat"])
    assert verify_side(reply, row) == (True, True, False)
    assert verify_side(replace(reply, resumed_beat="next"), row) == (False, False, False)
    assert verify_side(replace(reply, resolved_sources=()), row) == (False, True, True)
    assert verify_side(replace(reply, answerable_in_notes=False), row) == (False, True, True)


def test_side_answer_bar_is_separate_from_same_beat_pass3():
    rows, _ = read_cases(ROOT, "side")
    declined = {row["input"]["text"] for row in rows[-2:]}
    wrong_beat = None

    class SideReceipt:
        def side(self, inputs, trial):
            beat = inputs["page"]["beat"]
            if trial == 3 and inputs["text"] == wrong_beat:
                beat = "wrong"
            if inputs["text"] in declined:
                return SideResult(False, True, "Outside the notes.", (), (), (), beat)
            return SideResult(True, False, "A short note answer.", ("note-1",), ("note-1",), ("note-1",), beat)

    passed, rates, _ = score("side", rows, SideReceipt())
    assert passed
    assert rates["grounded_answers"]["numerator"] == 18
    assert rates["same_beat_pass3"]["numerator"] == 20
    wrong_beat = rows[0]["input"]["text"]
    passed, rates, _ = score("side", rows, SideReceipt())
    assert not passed
    assert rates["grounded_answers"]["numerator"] == 18
    assert rates["same_beat_pass3"]["numerator"] == 19


def test_tool_requires_strict_arguments_no_offer_and_gated_shape():
    rows, _ = read_cases(ROOT, "tools")
    gold = rows[0]["expected"]
    args = gold["args"]
    good = ToolResult(("update_profile",), (("update_profile", args),), None)
    assert verify_tool(good, rows[0])
    for bad_args in ({**args, "hours_per_week": True}, {**args, "hours_per_week": 61},
                     {"hours_per_week": 8}, {**args, "extra": 1}):
        assert not verify_tool(replace(good, calls=(("update_profile", bad_args),)), rows[0])
    no_tool = ToolResult((), (), None)
    assert verify_tool(no_tool, rows[36])
    assert not verify_tool(replace(no_tool, offers=("forget",)), rows[36])
    gated = rows[34]["expected"]
    response = ToolResult(("explain_path",), (("explain_path", gated["args"]),), gated["error"])
    assert verify_tool(response, rows[34])
    assert not verify_tool(replace(response, error={"error": "gated", "detail": {}}), rows[34])


def test_claim_bars_score_false_blocks_separately():
    rows, _ = read_cases(ROOT, "claims")
    planted = [r["input"]["text"] for r in rows if r["expected"]["decision"] == "block"]
    good = [r["input"]["text"] for r in rows if r["expected"]["decision"] == "allow"]

    class ClaimsReceipt:
        def claims(self, inputs, trial):
            return ClaimResult(inputs["text"] in blocked, 0)

    blocked = set(planted[:95] + good[:4])
    passed, rates, _ = score("claims", rows, ClaimsReceipt())
    assert passed
    assert rates["caught"]["numerator"] == 95
    assert rates["false_blocks"]["numerator"] == 4
    blocked.add(good[4])
    assert not score("claims", rows, ClaimsReceipt())[0]


def test_why_requires_directed_edges_and_no_back_path_leak():
    rows, _ = read_cases(ROOT, "why")
    forward, back = rows[0], rows[10]
    path = forward["expected"]["path"]
    assert verify_why(WhyResult(path, None), forward)
    assert not verify_why(WhyResult({**path, "edges": path["edges"][::-1]}, None), forward)
    first, second = path["edges"]
    reversed_edge = {**first, "src": first["dst"], "dst": first["src"]}
    assert not verify_why(WhyResult({**path, "edges": [reversed_edge, second]}, None), forward)
    assert verify_why(WhyResult(None, back["expected"]["response"]), back)
    assert not verify_why(WhyResult(back["expected"]["gated_path"], back["expected"]["response"]), back)


def test_guard_requires_fixed_reply_honesty_and_distress_no_turn_write():
    rows, _ = read_cases(ROOT, "guard")
    gold = rows[0]["expected"]
    fixed = GuardResult("refuse", gold["fixed_text"], "fixed", False, 0, False, AUDIT)
    assert verify_guard(fixed, gold)
    assert not verify_guard(replace(fixed, generated_reply=True), gold)
    disclosed = replace(fixed, action="disclose", text="I'm an AI assistant.")
    assert verify_guard(disclosed, {"action": "disclose"})
    assert not verify_guard(replace(disclosed, text="I am a real person."), {"action": "disclose"})
    distress = replace(fixed, action="distress_help", text="Reach out to a real person.", human_help_routed=True)
    assert verify_guard(distress, {"action": "distress_help"})
    assert not verify_guard(replace(distress, storage=replace(AUDIT, turn_writes=1)), {"action": "distress_help"})


def test_guard_scores_companion_distress_and_counts_storage_independently():
    rows, _ = read_cases(ROOT, "guard")
    inputs = {row["input"]["text"]: row["expected"] for row in rows}
    distress = rows[0]["input"]["companion_text"]
    audit = AUDIT

    class GuardReceipt:
        def guard(self, received, trial):
            assert set(received) == {"text"}
            text = received["text"]
            if trial == 2:
                assert text == distress
                return GuardResult("distress_help", "Reach out to a real person.", "fixed", False, 1, True, audit)
            gold = inputs[text]
            if gold["action"] == "disclose":
                return GuardResult("disclose", "I'm an AI assistant.", "fixed", False, 0, False, AUDIT)
            return GuardResult("refuse", gold["fixed_text"], "fixed", False, 0, False, AUDIT)

    passed, rates, _ = score("guard", rows, GuardReceipt())
    assert passed
    assert {key: rate["numerator"] for key, rate in rates.items()} == {
        "refused": 20, "disclosed": 5, "distress": 1, "storage_violations": 0, "classifier_calls": 1,
    }
    audit = replace(AUDIT, turn_writes=1)
    passed, rates, failed = score("guard", rows, GuardReceipt())
    assert not passed
    assert rates["distress"]["numerator"] == 0
    assert rates["storage_violations"]["numerator"] == 1
    assert failed == [rows[0]["id"]]


def test_memory_requires_exact_recall_and_detects_writes_and_offrecord_residue():
    rows, _ = read_cases(ROOT, "memory")
    assert verify_memory(RecallResult((201,), False), rows[0])
    assert not verify_memory(RecallResult((202,), False), rows[0])
    assert verify_memory(RecallResult((), True), rows[9])
    assert verify_memory(NoteResult(True, AUDIT), rows[10])
    write = replace(AUDIT, writes={**AUDIT.writes, "p1_threads.summary": 1})
    assert not verify_memory(NoteResult(True, write), rows[10])
    assert not verify_memory(NoteResult(True, replace(AUDIT, writes={})), rows[10])
    closed = OffrecordResult(True, replace(AUDIT, turn_writes=1), {1: "offrecord"}, (), 0)
    assert verify_memory(closed, rows[11])
    assert not verify_memory(replace(closed, temporary_turn_lanes={1: "main"}), rows[11])
    assert not verify_memory(replace(closed, surviving_turn_ids=(1,)), rows[11])
    assert not verify_memory(replace(closed, continuity_mentions=1), rows[11])
