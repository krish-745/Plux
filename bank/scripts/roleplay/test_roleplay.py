import json
from pathlib import Path
from bank.scripts.roleplay.check import covered, score

HERE = Path(__file__).parent
ROOT = HERE.parents[2]

def test_briefs():
    rows = json.loads((HERE / "briefs.json").read_text(encoding="utf-8"))
    skills = set()
    for graph in ("cs", "common"):
        skills.update(x["id"] for x in json.loads((ROOT / f"seed_data/kg/{graph}/kg_skills.json").read_text(encoding="utf-8")))
    assert len(rows) == len({r["id"] for r in rows}) == 20
    assert sum(r["kind"] == "probability" for r in rows) == 15
    assert sum(r["kind"] == "professor" for r in rows) == 5
    for row in rows:
        assert row["title"] and row["scenario"] and row["persona"]["role"]
        assert set(row["skills"]) <= skills
        assert bool(row["skills"]) == (row["kind"] == "probability")
        if row["kind"] == "professor":
            assert row["persona"]["research_area"]
        points = row["points"]
        assert 3 <= len(points) <= 5 and len({p["id"] for p in points}) == len(points)
        assert all(p["expected"] and p["triggers"] and p["probes"] for p in points)
        good = "; ".join(p["triggers"][0] for p in points)
        assert all(covered(row, good).values()) and score(row, good) == 1
        assert not any(covered(row, "unrelated").values()) and score(row, "unrelated") == 0
