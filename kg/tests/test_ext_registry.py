"""T211: held external sources retain content identity and licence metadata."""
import csv
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT.parent / "pipeline" / "ext_archive_index.csv"
REGISTRIES = sorted(ROOT.glob("*/ext/sources.json"))


@pytest.fixture(scope="module")
def archive_by_sha():
    with INDEX.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_sha = {row["sha256"]: row for row in rows}
    assert len(by_sha) == len(rows)
    return by_sha


@pytest.mark.parametrize("registry", REGISTRIES, ids=lambda path: path.parent.parent.name)
def test_held_sources_have_archive_and_licence(registry, archive_by_sha):
    for row in json.loads(registry.read_text(encoding="utf-8")):
        assert re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), row["id"]
        member = archive_by_sha.get(row["sha256"])
        assert member is not None, row["id"]
        for field in ("archive", "archive_path", "doc_type", "licence_id", "status", "attribution", "sub_area"):
            assert row[field] and row[field] == member[field], (row["id"], field)
        assert row["status"] in {"ship", "ship_nc", "link", "verify"}, row["id"]
        assert isinstance(row["nc"], bool) and row["nc"] == (member["nc"] == "true"), row["id"]
        if row["status"] == "ship_nc":
            assert row["nc"] is True, row["id"]
        if row["status"] == "link":
            assert "text" not in row, row["id"]
