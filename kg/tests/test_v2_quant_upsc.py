"""T214 checks for the archive staging tree and graph coverage."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_upsc_catalogue_is_licensed_and_unserved():
    ext = ROOT / "upsc" / "ext"
    sources = {row["id"]: row for row in read(ext / "sources.json")}
    entries = read(ext / "catalog.json")
    areas = {row["sub_area"].split("_")[0] for row in entries}
    assert areas == {f"G{number}" for number in range(1, 14)} - {"G6"}
    assert {sid for row in entries for sid in row["source_ids"]} == sources.keys()
    assert all(r["status"] in {"ship", "ship_nc"} for r in sources.values())
    assert all(sources[sid]["sub_area"] == row["sub_area"] for row in entries for sid in row["source_ids"])
    assert not (ext / "resources").exists()
    assert not (ROOT.parent / "seed_data" / "kg" / "upsc").exists()


def test_loaded_quant_files_have_packaged_teaching_links():
    goal = next(row for row in read(ROOT / "cs" / "goals.json") if row["id"] == "goal_quant")
    quant_skills = {row["skill"] for row in goal["skills"]}
    areas = set()
    for graph in ("cs", "common", "econ"):
        path = ROOT / graph / "ext" / "sources.json"
        sources = {r["sha256"]: r for r in read(path) if r.get("sub_area", "").startswith("F")}
        seed = ROOT.parent / "seed_data" / "kg" / graph
        resources = {r["id"]: r for r in read(seed / "kg_resources.json") if r["sha256"] in sources}
        edges = {}
        for row in read(seed / "kg_edges.json"):
            if row["type"] == "covers" and row["src"] in resources:
                edges.setdefault(row["src"], set()).add(row["dst"])
        for rid, resource in resources.items():
            source = sources[resource["sha256"]]
            assert source["doc_type"] not in {"pset", "exam", "pset_solution", "exam_solution", "answer_key"}
            assert resource["role"] == "teach" and resource["attribution"] == source["attribution"]
            assert edges[rid]
            if graph != "econ":
                assert edges[rid] <= quant_skills
            areas.add(source["sub_area"].split("_")[0])
    assert {"F1", "F2", "F4", "F6", "F8", "F10"} <= areas
