import json
import logging
from datetime import date

from prototype.api import todo_seed


def test_dated_row_goal_ids_override_legacy_join_and_unknown_ids_are_ignored(tmp_path, monkeypatch, caplog):
    row = {
        "id": "generic-scholarship", "kind": "scholarship", "title": "Synthetic scholarship",
        "goal_ids": ["goal_quant", "goal_unknown"],
        "date_kind": "application_deadline", "status": "published",
        "valid_from": "2026-12-10", "valid_to": "2026-12-10",
        "published_by": "Test publisher", "source_url": "https://example.org",
        "eligibility": "Check criteria.", "last_checked": "2026-12-03",
        "refresh_days": 7, "verified_by": "test", "demo": False,
    }
    (tmp_path / "rows.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    monkeypatch.setattr(todo_seed, "DATED_DIRECTORY", tmp_path)
    caplog.set_level(logging.WARNING)

    sources = todo_seed.dated_rows("demo", date(2026, 12, 3))

    assert len(sources) == 1
    assert sources[0]["eligibility"]["goals"] == ["GOAL_QUANT"]
    assert "goal_unknown" in caplog.text
    assert "generic-scholarship" in caplog.text


def test_dated_row_with_only_unknown_goal_ids_is_skipped_with_warning(tmp_path, monkeypatch, caplog):
    row = {
        "id": "unknown-project", "kind": "project", "title": "Synthetic project",
        "goal_ids": ["goal_unknown"],
        "date_kind": "event", "status": "published",
        "valid_from": "2026-12-10", "valid_to": "2026-12-10",
        "published_by": "Test publisher", "source_url": "https://example.org",
        "eligibility": "Check criteria.", "last_checked": "2026-12-03",
        "refresh_days": 7, "verified_by": "test", "demo": False,
    }
    (tmp_path / "rows.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    monkeypatch.setattr(todo_seed, "DATED_DIRECTORY", tmp_path)
    caplog.set_level(logging.WARNING)

    assert todo_seed.dated_rows("demo", date(2026, 12, 3)) == []
    assert "unknown-project" in caplog.text
    assert "goal_unknown" in caplog.text
