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
    status = judge_status(agreed_rows(1) + [{"human_label": "pass"}] * 49)
    assert not status.available
    assert status.n == 50
    assert "1 paired" in status.reason


def test_kappa_degenerate_and_unequal_marginals():
    assert cohen_kappa([], []) is None
    assert cohen_kappa(["pass"] * 50, ["pass"] * 50) == 1.0
    assert cohen_kappa(["pass"] * 50, ["fail"] * 50) == 0.0
    assert cohen_kappa(
        ["pass", "pass", "pass", "fail"], ["pass", "pass", "fail", "fail"]
    ) == 0.5
    with pytest.raises(ValueError):
        cohen_kappa(["pass"], [])
    assert judge_status([{"human_label": "pass", "model_label": "pass"}] * 50).available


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
