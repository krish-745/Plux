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
