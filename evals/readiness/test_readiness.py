import json
import os
from pathlib import Path
import subprocess
import sys

from evals.readiness.crosswalk import Graph, build_row


RELEASE = "ed284d0d8293807ad291bfeecae5f261ac03fdf4"
BASE = "9deb8a30f865bcf0bab1337d9d146349522395a5"
RELEASE_V55 = "ad0d660a587a8b9444e527128b79684c8a0afdf9"
BASE_V55 = "7dbf34ca0a939d70e71f8a0006a8339bdabe1df1"
ROOT = Path(__file__).resolve().parents[2]


def test_cli_rebuilds_byte_identically_and_covers_every_feature(tmp_path):
    for name in ("a", "b"):
        subprocess.run(
            [sys.executable, "-m", "evals.readiness", "--release", RELEASE, "--base", BASE,
             "--out", str(tmp_path / (name + ".json")), "--md", str(tmp_path / (name + ".md"))],
            check=True, cwd=ROOT, env={**os.environ, "LLM_FAKE": "1"}, timeout=600,
        )
    for suffix in ("json", "md"):
        assert (tmp_path / f"a.{suffix}").read_bytes() == (tmp_path / f"b.{suffix}").read_bytes()
    report = json.loads((tmp_path / "a.json").read_bytes())
    assert len({row["card"] for row in report["crosswalk"]}) == 53
    assert report["bank"]["tiers"] == {"machine-checked": 11787, "proposed": 4396}
    assert report["bank"]["mock_forms_seed_0"]["goal_gate_cs"] == {"short_slots": 0, "status": "full"}
    assert report["bank"]["mock_forms_seed_0"]["goal_designer"]["status"] == "practice_only"
    assert report["stock_scenes"]["mvp"]["count"] == 17
    assert report["stock_scenes"]["base"]["count"] is None
    assert len(report["release_routes"]) == sum(r["units"] for r in report["goal_unit_supply"])
    assert any(r["card"] == "first_version" and r["skill_or_topic"] == "fnd_l2_a_first_version"
               and r["practice_units"] for r in report["crosswalk"])
    assert_feature_verdicts(report)


def test_cli_rebuilds_v55_with_every_feature(tmp_path):
    out = tmp_path / "v55.json"
    subprocess.run(
        [sys.executable, "-m", "evals.readiness", "--release", RELEASE_V55, "--base", BASE_V55,
         "--out", str(out)],
        check=True, cwd=ROOT, env={**os.environ, "LLM_FAKE": "1"}, timeout=600,
    )
    report = json.loads(out.read_bytes())
    assert report["inputs"]["bank_version"] == "bank v55"
    assert_feature_verdicts(report)


def assert_feature_verdicts(report):
    assert {feature["feature"] for feature in report["features"]} == {
        "Onboarding", "Today and Plan", "Board", "Arena", "Notebook",
        "You", "Dock", "Studio", "Deep goals", "Phase L",
    }
    assert len(report["features"]) == 10
    for feature in report["features"]:
        assert feature["verdict"] in {"complete", "thin", "missing"}
        assert feature["assets"]
        for a in feature["assets"]:
            assert "count" in a and a["need"] > 0 and a["requirement"]
            if a["count"] is None:
                assert a["gaps"][0]["status"] == "unknown"
                assert a["gaps"][0]["search"] and a["gaps"][0]["ticket"]
        for outcome in feature["outcomes"]:
            if outcome["status"] == "measured":
                assert outcome["n"] > 0
            else:
                assert outcome["status"] == "no outcome yet" and outcome["ticket"]
                assert feature["verdict"] != "complete"


def test_removed_note_survives_as_an_explicit_gap():
    bank = {"frontend_aliases": {}, "authored_note_sources": {}}
    data = {
        "nodes": {"skills": ["unit"], "notes": ["note1"]},
        "available": ["notes", "questions", "edges"],
        "questions": {"q1": {"tier": "machine-checked", "band": "easy", "eligible": True, "source": "hash"}},
        "note_sources": {"note1": "source-sha256:abc"},
        "edges": [["note1", "covers", "unit", 1], ["q1", "tests", "unit", 1]],
    }
    full = build_row(Graph("cs", data), "card", "unit", {"unit"}, bank, {"card"})
    data["nodes"]["notes"] = []  # Leave the dangling edge to catch false note matches.
    removed = build_row(Graph("cs", data), "card", "unit", {"unit"}, bank, {"card"})
    assert full["notes"] == ["note1"]
    assert full["sources"]["notes"] == {"note1": "source-sha256:abc"}
    assert removed["notes"] == []
    assert any(g["status"] == "missing" and g["asset"] == "note" and g["ticket"] == "T179"
               for g in removed["gaps"])
    assert removed["questions"] == full["questions"] == {
        "total": 1, "tier_by_band": [{"tier": "machine-checked", "band": "easy", "count": 1}], "serveable": 1,
    }


def test_missing_asset_table_fails_closed():
    data = {"nodes": {"topics": ["unit"]}, "available": ["edges"], "questions": {},
            "note_sources": {}, "edges": []}
    row = build_row(Graph("design", data), "card", "unit", {"unit"}, {}, None)
    assert row["notes"] is None and row["questions"] is None and row["scenes"] is None
    assert {"note", "questions", "scene"} <= {g["asset"] for g in row["gaps"] if g["status"] == "unknown"}
