"""Keep T195 brief metadata tied to the authored knowledge graphs."""

import json
from pathlib import Path

import pytest

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
SCRIPT_FILES = (
    ("roleplay/briefs.json", 10),
    ("viva/briefs.json", 12),
    ("interview/scripts.json", 15),
    ("pitch/panel.json", 10),
    ("sim_customers/customers.json", 10),
)


def topic_ids(topics):
    for node in topics:
        if "id" in node:
            yield node["id"]
        yield from topic_ids(node.get("children", []))


@pytest.fixture(scope="module")
def kg_skill_ids():
    seeded = {
        skill["id"]
        for path in (ROOT / "seed_data/kg").glob("*/kg_skills.json")
        for skill in json.loads(path.read_text(encoding="utf-8-sig"))
    }
    authored = set()
    for path in (ROOT / "kg").glob("*/*/courses/*.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            authored.update(topic_ids(data.get("topics", [])))
    return seeded & authored


@pytest.mark.parametrize(("filename", "count"), SCRIPT_FILES)
def test_script_metadata(filename, count, kg_skill_ids):
    data = json.loads((HERE / filename).read_text(encoding="utf-8-sig"))
    rows = data["scripts"] if isinstance(data, dict) else data
    assert len(rows) == count
    for row in rows:
        ids = row["skill_ids"]
        assert isinstance(ids, list) and ids and len(ids) == len(set(ids)), row["id"]
        assert set(ids) <= kg_skill_ids, (row["id"], set(ids) - kg_skill_ids)
        assert set(row["skills"]) <= set(ids), row["id"]
        rubric = row["gold_rubric"]
        assert len(rubric) >= 2
        assert len({entry["criterion"] for entry in rubric}) == len(rubric)
        for entry in rubric:
            assert entry["criterion"].strip()
            anchors = entry["anchors"]
            assert set(anchors) == {"0", "1", "2"}
            assert len({anchor.strip() for anchor in anchors.values() if anchor.strip()}) == 3
