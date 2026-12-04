import json
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from seed.dated.loader import DATA_DIR, load_release_rows, load_review_rows, schedule_for

CHECKED = date(2026, 12, 3)
ROW = {
    "id": "fixture",
    "kind": "exam",
    "title": "Synthetic exam",
    "goal_ids": ["goal_gate_cs"],
    "date_kind": "event",
    "status": "published",
    "valid_from": "2026-12-13",
    "valid_to": "2026-12-14",
    "published_by": "Test publisher",
    "source_url": "https://example.org",
    "eligibility": "Test eligibility",
    "last_checked": CHECKED.isoformat(),
    "refresh_days": 3,
    "verified_by": "test-fixture",
    "demo": False,
}


def write_rows(directory, *rows, filename="rows.jsonl"):
    (directory / filename).write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")


def test_checked_in_seed_schema_and_counts():
    rows = load_review_rows()
    assert {row.kind for row in rows} == {
        "exam", "scholarship", "fellowship", "open_source", "hackathon",
        "internship", "research", "platform", "project",
    }
    assert all(row.source_url.scheme == "https" for row in rows)
    assert all(not row.demo for row in rows)
    assert any(row.status == "not_published" for row in rows)
    print("Rows by kind and status:", dict(sorted(Counter((row.kind, row.status) for row in rows).items())))
    print("Release rows on 2026-12-03:", len(load_release_rows(as_of=CHECKED)))


def test_every_dated_row_has_required_fields():
    required = {
        "id", "kind", "title", "goal_ids", "date_kind", "status", "valid_from",
        "valid_to", "published_by", "source_url", "eligibility", "last_checked",
        "refresh_days", "verified_by", "demo",
    }
    for path in sorted(DATA_DIR.glob("*.jsonl")):
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                missing = required - json.loads(line).keys()
                assert not missing, f"{path}:{line_number}: missing fields {sorted(missing)}"


def test_every_dated_row_has_known_goal_ids():
    graph_dir = Path(__file__).resolve().parents[1] / "seed_data" / "kg"
    valid_goal_ids = {
        goal["id"]
        for path in graph_dir.glob("*/kg_goals.json")
        for goal in json.loads(path.read_text(encoding="utf-8"))
    }
    assert valid_goal_ids
    for row in load_review_rows():
        assert row.goal_ids, row.id
        unknown = set(row.goal_ids) - valid_goal_ids
        assert not unknown, f"{row.id}: unknown goal IDs {sorted(unknown)}"


def test_legacy_external_row_loads_without_goal_ids(tmp_path):
    legacy = {key: value for key, value in ROW.items() if key != "goal_ids"}
    write_rows(tmp_path, legacy)
    row, = load_release_rows(as_of=CHECKED, directory=tmp_path)
    assert row.goal_ids == ()


@pytest.mark.parametrize(
    ("values", "day", "visible"),
    [
        ({}, 3, True),  # A verified future event can be scheduled.
        ({}, 6, True),  # The last day of the refresh window is included.
        ({}, 7, False),
        ({}, 2, False),  # The receipt is dated after as_of.
        ({"valid_from": "2026-12-02", "valid_to": "2026-12-03"}, 3, True),
        ({"valid_from": "2026-12-02", "valid_to": "2026-12-03"}, 4, False),
        ({"verified_by": None}, 3, False),
        ({"demo": True}, 3, False),
        ({"status": "not_published", "valid_from": None, "valid_to": None}, 3, False),
    ],
)
def test_release_and_schedule_share_safety_checks(tmp_path, values, day, visible):
    write_rows(tmp_path, ROW | values)
    as_of = date(2026, 12, day)
    released = load_release_rows(as_of=as_of, directory=tmp_path)
    result = schedule_for("fixture", as_of=as_of, directory=tmp_path)
    if visible:
        assert len(released) == 1
        assert result == released[0]
    else:
        assert released == ()
        assert result == "not published"
    assert schedule_for("unknown-id", as_of=as_of, directory=tmp_path) == "not published"


@pytest.mark.parametrize(
    "values",
    [
        {"valid_to": None},
        {"status": "not_published"},
        {"valid_to": "2026-12-01"},
        {"date_kind": "application_deadline"},
        {"verified_by": "  "},
        {"demo": "false"},
        {"refresh_days": 0},
        {"goal_ids": []},
    ],
)
def test_invalid_rows_fail_with_source_location(tmp_path, values):
    write_rows(tmp_path, ROW, ROW | values)
    with pytest.raises(ValueError, match=r"rows\.jsonl:2:"):
        load_review_rows(tmp_path)


def test_duplicate_ids_across_files_fail(tmp_path):
    write_rows(tmp_path, ROW)
    write_rows(tmp_path, ROW, filename="second.jsonl")
    with pytest.raises(ValueError, match=r"second\.jsonl:1: duplicate dated row ID fixture"):
        load_release_rows(as_of=CHECKED, directory=tmp_path)
