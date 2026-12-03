"""Validate the checked-in V6 map and, when supplied, the local T214 receipts."""

import csv
import json
import os
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "kg" / "ext" / "v6_skill_map.csv"


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def mapping_key(row):
    return row["field"], row["sub_area"], row["v6_skill"]


def local_path(variable):
    if not (path := os.getenv(variable)):
        pytest.skip(f"Set {variable} to verify the local V2 receipt")
    return Path(path)


def test_mapped_skills_are_real_graph_leaves():
    skill_ids = {
        path.parent.name: {row["id"] for row in read_json(path)}
        for path in (ROOT / "seed_data" / "kg").glob("*/kg_skills.json")
    }
    quant = next(row for row in read_json(ROOT / "kg/cs/goals.json") if row["id"] == "goal_quant")
    quant_ids = {row["skill"] for row in quant["skills"]}
    mapping = csv_rows(MAP)
    assert mapping and skill_ids
    by_key = defaultdict(set)
    for row in mapping:
        graph, skill = row["graph"], row["skill_id"]
        assert all(mapping_key(row)) and row["note"]
        assert row["match"] in {"exact", "close", "none"}
        assert (graph, skill) not in by_key[mapping_key(row)]
        by_key[mapping_key(row)].add((graph, skill))
        if row["match"] == "none":
            assert graph == skill == ""
            continue
        assert skill in skill_ids.get(graph, set()), row
        if row["field"] == "quant" and graph != "econ":
            assert skill in quant_ids, row
    assert all(("", "") not in targets or len(targets) == 1 for targets in by_key.values())


def test_map_includes_all_v2_index_tags():
    index = local_path("FUNDA_V6_INDEX")
    mapping = csv_rows(MAP)
    fields = {"quant", "upsc", "core_engg", "core_mech", "core_cse"}
    expected = {
        (row["field"], row["sub_area"], row["skill"])
        for row in csv_rows(index / "subarea_map.csv")
        if row["field"] in fields
    }
    expected.update(
        (row["field"], row["sub_area"], tag.strip())
        for row in csv_rows(index / "manifest.csv")
        if row["field"] in fields
        for tag in row["skills"].split(";")
        if tag.strip()
    )
    assert {mapping_key(row) for row in mapping} == expected


def test_selected_files_have_a_matching_v2_tag_and_graph_skill():
    selection = csv_rows(local_path("FUNDA_V6_SELECTION"))
    index = local_path("FUNDA_V6_INDEX")
    assert selection
    manifest = {row["dest_path"]: row for row in csv_rows(index / "manifest.csv")}
    targets = defaultdict(set)
    for row in csv_rows(MAP):
        if row["skill_id"]:
            targets[mapping_key(row)].add(row["skill_id"])

    seen_hashes = set()
    for row in selection:
        source = manifest[row["dest_path"]]
        assert source["field"] == row["field"]
        assert source["sha256"] == row["sha256"]
        assert source["status"] == row["licence_status"] in {"ship", "ship_nc"}
        assert row["sha256"] not in seen_hashes
        assert row["rank_reason"]
        seen_hashes.add(row["sha256"])
        assert any(
            row["skill_id"] in targets[row["field"], source["sub_area"], tag.strip()]
            for tag in source["skills"].split(";")
        ), row
