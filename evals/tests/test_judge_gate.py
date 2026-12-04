"""Synthetic checks for the T090 judge calibration gate."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys

import pytest

from evals.judge.gate import judge_status, show_score
from evals.judge.kappa import cohen_kappa


def agreed_rows(n: int) -> list[dict[str, str]]:
    rows = []
    for i in range(n):
        label = ("pass", "fail")[i % 2]
        rows.append({
            "reply_id": f"synthetic-{i:02d}",
            "call_type": "example",
            "human_label": label,
            "labeller_role": "reviewer",
            "model_label": label,
        })
    return rows


def test_high_agreement_at_threshold_is_available():
    rows = agreed_rows(50)
    for row in rows[:10]:
        row["model_label"] = "fail" if row["human_label"] == "pass" else "pass"
    status = judge_status(rows)
    assert status.available
    assert status.kappa == 0.6
    assert status.n == 50
    assert show_score(0.0, status) == 0.0


def test_low_agreement_is_unavailable():
    rows = agreed_rows(50)
    for row in rows:
        row["model_label"] = "fail" if row["human_label"] == "pass" else "pass"
    status = judge_status(rows)
    assert not status.available
    assert status.kappa == -1.0
    assert show_score(0.8, status) == "UNAVAILABLE"


def test_fewer_than_50_human_labels_is_unavailable():
    status = judge_status(agreed_rows(49) + [{"model_label": "pass"}, {"human_label": "  "}])
    assert not status.available
    assert status.n == 49


def test_incomplete_pairs_cannot_open_gate():
    unpaired = [{"reply_id": f"unpaired-{i:02d}", "human_label": "pass"} for i in range(49)]
    status = judge_status(agreed_rows(1) + unpaired)
    assert not status.available
    assert status.n == 50
    assert "1 paired" in status.reason


def test_kappa_degenerate_and_unequal_marginals():
    assert cohen_kappa([], []) is None
    assert cohen_kappa(["pass"] * 50, ["pass"] * 50) is None
    assert cohen_kappa(["pass"] * 50, ["fail"] * 50) == 0.0
    assert cohen_kappa(
        ["pass", "pass", "pass", "fail"], ["pass", "pass", "fail", "fail"]
    ) == 0.5
    with pytest.raises(ValueError):
        cohen_kappa(["pass"], [])
    constant_rows = [
        {"reply_id": f"const-{i:02d}", "human_label": "pass", "model_label": "pass"}
        for i in range(50)
    ]
    constant_status = judge_status(constant_rows)
    assert not constant_status.available
    assert constant_status.kappa is None
    assert "undefined" in constant_status.reason.lower()
    assert show_score(0.9, constant_status) == "UNAVAILABLE"


def test_disjoint_label_sets_are_unavailable():
    rows = agreed_rows(50)
    for row in rows:
        row["model_label"] = row["model_label"].upper()
    status = judge_status(rows)
    assert not status.available
    assert status.kappa is None
    assert "disjoint" in status.reason.lower()
    assert show_score(0.9, status) == "UNAVAILABLE"


def test_oov_model_label_on_three_classes_is_unavailable():
    classes = ("good", "ok", "bad")
    rows = [
        {
            "reply_id": f"cls-{i:02d}",
            "call_type": "example",
            "human_label": classes[i % 3],
            "labeller_role": "reviewer",
            "model_label": classes[i % 3],
        }
        for i in range(51)
    ]
    # Single OOV model label despite otherwise near-perfect agreement must fail closed.
    rows[0]["model_label"] = "unknown"
    status = judge_status(rows)
    assert not status.available
    assert status.kappa is None
    assert "out-of-vocabulary" in status.reason.lower()
    assert "unknown" in status.reason
    assert show_score(0.9, status) == "UNAVAILABLE"


def test_duplicate_and_missing_reply_id_are_unavailable():
    dup_rows = agreed_rows(50)
    dup_rows[1]["reply_id"] = dup_rows[0]["reply_id"]
    dup_status = judge_status(dup_rows)
    assert not dup_status.available
    assert "duplicate" in dup_status.reason.lower()
    assert show_score(0.9, dup_status) == "UNAVAILABLE"

    missing_rows = agreed_rows(50)
    missing_rows[0]["reply_id"] = "   "
    missing_status = judge_status(missing_rows)
    assert not missing_status.available
    assert "reply_id" in missing_status.reason.lower()


@pytest.mark.parametrize(
    "bad_row",
    [
        {"reply_id": "bad-1", "human_label": ["pass"], "model_label": "pass"},
        {"reply_id": "bad-2", "human_label": "pass", "model_label": {"label": "pass"}},
        {"reply_id": "bad-3", "human_label": 1, "model_label": "pass"},
        {"reply_id": "bad-4", "human_label": "pass", "model_label": True},
        {"reply_id": ["bad-5"], "human_label": "pass", "model_label": "pass"},
    ],
)
def test_non_string_and_unhashable_jsonl_labels_fail_closed(tmp_path: Path, bad_row: dict):
    sheet = tmp_path / "bad.jsonl"
    rows = agreed_rows(50) + [bad_row]
    sheet.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    status = judge_status(sheet)
    assert not status.available
    assert status.kappa is None
    assert "expected string" in status.reason.lower()
    assert show_score(0.9, status) == "UNAVAILABLE"


def test_labels_schema_allows_null_model_label():
    schema_path = Path("evals/judge/labels.schema.json")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    model_prop = schema["properties"]["model_label"]
    types = (
        {branch.get("type") for branch in model_prop["anyOf"]}
        if "anyOf" in model_prop
        else set(model_prop["type"])
    )
    assert {"string", "null"}.issubset(types)


def test_csv_template_roundtrip(tmp_path: Path):
    sheet = tmp_path / "sheet.csv"
    subprocess.run([sys.executable, "-m", "evals.judge", "template", str(sheet)], check=True)
    with sheet.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        assert reader.fieldnames == [
            "reply_id", "call_type", "human_label", "labeller_role", "model_label",
        ]
        rows = list(reader)
    assert len(rows) == 50
    assert all(not any(row.values()) for row in rows)
    assert judge_status(sheet).n == 0

    for slot, row in zip(rows, agreed_rows(50), strict=True):
        slot.update(row)
    with sheet.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    assert judge_status(sheet) == judge_status(rows)


def test_jsonl_and_cli(tmp_path: Path):
    sheet = tmp_path / "sheet.jsonl"
    rows = agreed_rows(50) + [{"human_label": None, "model_label": "pass"}]
    sheet.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    assert judge_status(str(sheet)) == judge_status(rows)
    for command, expected in (
        ("kappa", 1.0),
        ("status", {"available": True, "kappa": 1.0, "n": 50, "reason": "calibrated"}),
    ):
        result = subprocess.run(
            [sys.executable, "-m", "evals.judge", command, str(sheet)],
            check=True, capture_output=True, text=True,
        )
        assert json.loads(result.stdout) == expected
