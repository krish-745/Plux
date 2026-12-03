import csv
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from evals.todos import __main__, checks
from experiments.prototype_1_3.realdata import TYPE_GOAL

TODAY = date(2026, 12, 3)


@pytest.fixture
def suggestion():
    return (
        {"source": {"id": "public-example", "demo": False}, "by": TODAY, "minutes": 10,
         "why": {"goal_id": "GOAL_DESIGNER", "skill": "spacing"}},
        {"id": "public-example", "source": "Catalogue entry", "verified": True, "demo": False,
         "valid_from": TODAY, "valid_to": TODAY, "last_checked": TODAY - timedelta(days=120),
         "eligibility": {"years": [2], "min_cgpa": 7.5, "programmes": ["Design"]},
         "minutes": 10, "skill_tags": ["spacing"]},
        {"goal_id": "GOAL_DESIGNER", "year": 2, "programme": "Design", "cgpa": 7.5, "cgpa_known": True,
         "weekly_hours_available": 1},
    )


def test_selection_reads_132_visible_profiles_and_is_deterministic():
    root = Path(__file__).resolve().parents[1] / "students"
    population, paths = checks.sample(root, TYPE_GOAL)
    assert population == 132
    assert len({path.stem for path in paths}) == 10
    assert paths == checks.sample(root, TYPE_GOAL)[1]
    assert len({TYPE_GOAL[checks.yaml.safe_load(path.read_text())["goal"]["type"]] for path in paths}) >= 5


@pytest.mark.parametrize(
    ("mutation", "field"),
    [
        ({"source": " "}, "grounded"),
        ({"verified": False}, "grounded"),
        ({"eligibility": {"years": [3]}}, "eligible"),
        ({"eligibility": {"unexpected": []}}, "eligible"),
        ({"last_checked": TODAY - timedelta(days=121)}, "fresh"),
        ({"last_checked": TODAY + timedelta(days=1)}, "fresh"),
        ({"valid_to": TODAY - timedelta(days=1)}, "fresh"),
        ({"valid_from": TODAY + timedelta(days=1)}, "fresh"),
        ({"last_checked": None}, "fresh"),
    ],
)
def test_planted_faults(suggestion, mutation, field):
    card, row, student = suggestion
    clean = checks.check(card, row, student, TODAY, "release")
    assert all(clean[key] == "PASS" for key in ("grounded", "eligible", "fresh"))
    assert checks.check(card, {**row, **mutation}, student, TODAY, "release")[field] == "FAIL"


def test_unresolved_source_and_unreported_demo_marker_fail_closed(suggestion):
    card, row, student = suggestion
    assert checks.check(card, None, student, TODAY, "release")["grounded"] == "FAIL"
    for mode in ("demo", "release"):
        result = checks.check(card, {**row, "demo": True}, student, TODAY, mode)
        assert all(result[key] == "BLOCKED" for key in ("grounded", "eligible", "fresh"))
        assert result["release_leak"] == (mode == "release")


def test_masked_role_source_resolves_without_showing_catalogue_id(suggestion):
    card, row, student = suggestion
    row["kind"] = "faculty"
    masked = checks.public_source_id(row)
    assert masked.startswith("role-") and row["id"] not in masked
    assert checks.check(card, row, student, TODAY, "release")["grounded"] == "FAIL"
    card["source"]["id"] = masked
    assert checks.check(card, row, student, TODAY, "release")["grounded"] == "PASS"


def test_blind_sheet_and_human_gate(suggestion, tmp_path):
    sample = [{"selected": 5} for _ in range(10)]
    result = checks.check(*suggestion, TODAY, "release")
    cases = [
        {"case_id": f"{i:02d}", "source_id": "internal", **result,
         "rating_row": {"case_id": f"{i:02d}", "title": "Try an exercise"}}
        for i in reversed(range(50))
    ]
    sheet = tmp_path / "ratings.csv"
    checks.rating_sheet(cases, sheet)
    assert "internal" not in sheet.read_text()
    blank = checks.relevance(cases, sheet)
    assert blank["status"] == "BLOCKED: awaiting human ratings"
    assert checks.summarize(cases, cases, "PASS", blank, sample)["status"] == "BLOCKED"
    with sheet.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["case_id"] == "00"
    for score, expected in [("3", "FAIL"), ("4", "PASS"), ("6", "invalid")]:
        with sheet.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=checks.RATING_FIELDS)
            writer.writeheader()
            writer.writerows({**row, "rating": score} for row in rows)
        if expected == "invalid":
            with pytest.raises(ValueError):
                checks.relevance(cases, sheet)
        else:
            rating = checks.relevance(cases, sheet)
            assert checks.summarize(cases, cases, "PASS", rating, sample)["status"] == expected
            leak = {"release_leak": True}
            assert checks.summarize(cases, [*cases, leak], "PASS", rating, sample)["status"] == "FAIL"


def test_cli_missing_producer(tmp_path, monkeypatch):
    monkeypatch.setattr(__main__, "git", lambda cmd, *args: "sha" if cmd == "rev-parse" else "")
    out = tmp_path / "out.json"
    assert __main__.main(["--engine-ref", "base", "--out", str(out)]) == 1
    assert json.loads(out.read_text())["status"] == "NOT_BUILT"
    assert out.with_suffix(".ratings.csv").read_text().split(",")[0] == "case_id"
