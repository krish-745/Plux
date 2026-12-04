"""T213 integrity checks for held and packaged external teaching resources."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEACHING_TYPES = {"article", "book", "chapter", "guide", "lecture_notes", "notes", "slides", "transcript",
                  "tutorial", "wiki_page"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("graph", ["me", "econ", "common"])
def test_ext_resources_link_to_local_leaves_and_packaged_sources(graph):
    root = ROOT / "kg" / graph / "ext"
    seed = ROOT / "seed_data" / "kg" / graph
    sources = {r["id"]: r for r in read(root / "sources.json")}
    skills = {r["id"] for r in read(seed / "kg_skills.json")}
    resources = {r["id"]: r for r in read(seed / "kg_resources.json")}
    covers = {(r["src"], r["dst"]) for r in read(seed / "kg_edges.json") if r["type"] == "covers"}
    docs = {r["sha256"] for r in read(seed / "documents.json")}
    files = sorted((root / "resources").glob("*.json"))
    assert files and sources
    seen = set()
    for file in files:
        for resource in read(file)["resources"]:
            source = sources[resource["from_source"]]
            rid = resource["id"]
            seen.add(source["id"])
            assert source["sha256"] in docs
            assert source["doc_type"] in TEACHING_TYPES
            assert source["status"] in {"ship", "ship_nc"}
            assert resources[rid]["sha256"] == source["sha256"]
            assert resources[rid]["attribution"] == source["attribution"]
            assert 1 <= len(resource["covers"]) <= 4
            assert all(r["skill"] in skills and (rid, r["skill"]) in covers for r in resource["covers"])
    assert seen == sources.keys()
