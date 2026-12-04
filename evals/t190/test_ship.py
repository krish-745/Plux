import hashlib
import json
from pathlib import Path

import pytest

from evals.labels.schema import VERSION, encode, opaque
from evals.t190.draft_quality import check_drafts
from evals.t190.ship import build, main


RUBRIC = "t190-question-draft-v1"
ITEM_ID = opaque("lp", ["T190", "question_draft", "Add 1 and 2?", ["3", "2", "1", "4"]])
BATCH_ID = opaque("lb", ["test-batch"])


def _jsonl(rows):
    return "".join(encode(row) + "\n" for row in rows).encode()


def make_inputs(root: Path, *, decision="approve", include_second_rater=True,
                hash_fault=False, extra_rating=False, map_line=1, pending=False):
    results = root / "results"
    pack = root / "pack"
    (results).mkdir(parents=True)
    for name in ("tune", "coordinator"):
        (pack / name).mkdir(parents=True)
    draft_rows = [
        {"graph": "common", "draft": {"id": "g_pass"}},
        {"graph": "common", "draft": {"id": "g_fix"}},
    ]
    draft_bytes = _jsonl(draft_rows)
    reasons = ["locator_audit_pending"] if pending else []
    verdicts = [
        {"line": 1, "graph": "common", "draft_id": "g_pass", "verdict": "pass", "reasons": []},
        {"line": 2, "graph": "common", "draft_id": "g_fix", "verdict": "fix",
         "reasons": reasons or ["invalid_question_schema"]},
    ]
    verdict_bytes = _jsonl(verdicts)
    (results / "drafts.jsonl").write_bytes(draft_bytes)
    (results / "verdicts.jsonl").write_bytes(verdict_bytes)
    receipt = {
        "draft_count": 2,
        "draft_sha256": hashlib.sha256(draft_bytes).hexdigest(),
        "verdicts_sha256": hashlib.sha256(verdict_bytes).hexdigest(),
        "verdict_counts": {"pass": 1, "fix": 1, "drop": 0},
    }
    if hash_fault:
        receipt["draft_sha256"] = "0" * 64
    (results / "summary.json").write_text(json.dumps(receipt), encoding="utf-8")

    item = {
        "schema_version": VERSION, "set_id": "T190", "type": "question_draft",
        "split": "tune", "rubric_version": RUBRIC, "batch_id": BATCH_ID,
        "item_id": ITEM_ID, "shuffle_seed": 190, "pilot": False,
        "blinded_content": {"prompt": "Add 1 and 2?", "options": ["3", "2", "1", "4"]},
    }
    batch = {
        "schema_version": VERSION, "set_id": "T190", "type": "question_draft",
        "split": "tune", "rubric_version": RUBRIC, "batch_id": BATCH_ID,
        "shuffle_seed": 190, "pilot": False, "item_ids": [ITEM_ID],
        "rater_handles": ["product-lead", "tech-1"],
    }
    source = {
        "item_id": ITEM_ID, "set_id": "T190", "type": "question_draft",
        "source_row": "g_pass", "source_ref": "synthetic-fixture",
        "source_line": map_line, "option_order": [0, 1, 2, 3],
    }
    (pack / "tune" / "items.jsonl").write_bytes(_jsonl([item]))
    (pack / "tune" / "batches.jsonl").write_bytes(_jsonl([batch]))
    (pack / "coordinator" / "source-map.jsonl").write_bytes(_jsonl([source]))
    ratings = [
        {"schema_version": VERSION, "set_id": "T190", "type": "question_draft",
         "split": "tune", "rubric_version": RUBRIC, "batch_id": BATCH_ID,
         "item_id": ITEM_ID, "rater_handle": "product-lead", "label": decision,
         "label_detail": {}, "rationale": "synthetic"},
    ]
    if include_second_rater:
        ratings.append({**ratings[0], "rater_handle": "tech-1"})
    if extra_rating:
        ratings.append({**ratings[0], "item_id": opaque("lp", ["outside"]), "rater_handle": "tech-1"})
    (pack / "tune" / "ratings.jsonl").write_bytes(_jsonl(ratings))
    return results, pack


def test_ship_emits_only_unanimously_approved_pass_drafts_as_practice(tmp_path):
    results, pack = make_inputs(tmp_path)
    out = tmp_path / "out" / "ship.jsonl"
    summary = build(results, pack, out)
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert summary["shipped_count"] == 1
    assert rows == [{
        "draft_id": "g_pass", "source_line": 1, "rater_count": 2,
        "use": "practice", "proof_eligible": False,
    }]


@pytest.mark.parametrize("fault", ["partial", "hash", "outside", "fix", "pending"])
def test_ship_fails_closed_without_writing_output(tmp_path, fault):
    kwargs = {
        "include_second_rater": fault != "partial",
        "hash_fault": fault == "hash",
        "extra_rating": fault == "outside",
        "map_line": 2 if fault == "fix" else 1,
        "pending": fault == "pending",
    }
    results, pack = make_inputs(tmp_path, **kwargs)
    out = tmp_path / "should-not-exist.jsonl"
    with pytest.raises((ValueError, KeyError)):
        build(results, pack, out)
    assert not out.exists()


def test_checker_marks_pending_locator_audits_as_fix():
    draft = {
        "graph": "common",
        "draft": {
            "id": "g_pending", "format": "mcq", "question_text": "Q?",
            "solution": "Because.", "reasoning_form": "compute",
            "tests": [{"skill": "addition", "w": 1}], "needs_figure": False,
            "options": ["A", "B", "C", "D"], "answer": "A",
            "provenance": {
                "kind": "original", "reference": "kg/common/common/courses/MAX01.json#addition",
                "locator_audit": "pending",
            },
        },
    }
    sources = {"addition": {
        "curriculum": {"path": "kg/common/common/courses/MAX01.json", "topic": "Addition"},
        "evidence": [{"kind": "reference", "url": "https://example.org/addition"}],
    }}
    row, = check_drafts([draft], [], sources)
    assert row["verdict"] == "fix"
    assert "locator_audit_pending" in row["reasons"]


def test_rejected_code_pass_draft_is_not_shipped(tmp_path):
    results, pack = make_inputs(tmp_path, decision="reject")
    out = tmp_path / "rejected.jsonl"
    summary = build(results, pack, out)
    assert summary["shipped_count"] == 0
    assert out.read_bytes() == b""


def test_ship_cli_exits_2_without_output_for_missing_inputs(tmp_path):
    out = tmp_path / "missing.jsonl"
    with pytest.raises(SystemExit) as exc:
        main(["--results", str(tmp_path / "missing-results"), "--pack", str(tmp_path / "missing-pack"),
              "--out", str(out)])
    assert exc.value.code == 2
    assert not out.exists()
