"""Checks for the C3 external-course catalogue."""

import csv
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
def graph_skill_ids():
    import glob
    root = Path(__file__).resolve().parents[3]
    ids = set()
    for f in glob.glob(str(root / "seed_data/kg/*/kg_skills.json")):
        ids |= {s["id"] for s in json.loads(Path(f).read_text())}
    return ids


def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_resource_schema_and_skill_ids():
    skills = graph_skill_ids()
    rows = jsonl(HERE / "resources_me.jsonl")
    assert rows
    assert len({r["id"] for r in rows}) == len(rows)
    for row in rows:
        assert row.get("url"), row.get("id")
        assert row.get("licence"), row.get("id")
        assert row.get("as_of") == "2026-12-04", row.get("id")
        assert row.get("status") == "proposed", row.get("id")
        assert row.get("provider") in {"NPTEL", "MIT OpenCourseWare"}
        assert row.get("maps_to_course", "").startswith(("MEX", "CEX", "CSX", "MAX", "EEX", "PHX", "HSX"))
        for cover in row.get("covers", []):
            assert cover["skill"] in skills, (row["id"], cover["skill"])
            assert 0.2 <= cover["w"] <= 1.0


def test_every_input_course_is_resource_or_unmatched():
    resources = jsonl(HERE / "resources_me.jsonl")
    unmatched = jsonl(HERE / "unmatched.jsonl")
    resource_titles = {(r["provider"], r["title"]) for r in resources}
    unmatched_keys = {(r.get("provider"), r.get("title")) for r in unmatched}
    assert not resource_titles & unmatched_keys

    # The lane's input was the 88 NPTEL Mechanical courses listed for Jul-Dec 2026 (rules tables, T033).
    nptel = [r for r in resources if r["provider"] == "NPTEL"] + [r for r in unmatched if r.get("provider") == "NPTEL"]
    assert len(nptel) == 88

    for raw in (REPO / "seed/core_engg/collected/ocw_me.jsonl").read_text().splitlines():
        course = json.loads(raw)
        key = ("MIT OpenCourseWare", course["title"])
        assert key in resource_titles or key in unmatched_keys, course["course_number"]


def test_unmatched_rows_are_explained_and_sourced():
    for row in jsonl(HERE / "unmatched.jsonl"):
        assert row.get("reason")
        assert row.get("source_url") or row.get("url")
        assert row.get("as_of") == "2026-12-04"
        assert row.get("status") == "proposed"
