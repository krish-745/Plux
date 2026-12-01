import json
from pathlib import Path
from bank.scripts.viva.check import covered

HERE = Path(__file__).parent
ROOT = HERE.parents[2]

def test_sets():
    rows = json.loads((HERE / "briefs.json").read_text(encoding="utf-8"))
    skills = set()
    for graph in ("founder", "design"):
        skills.update(s["id"] for s in json.loads((ROOT / f"seed_data/kg/{graph}/kg_skills.json").read_text(encoding="utf-8")))
    assert len(rows) == len({r["id"] for r in rows}) == 12
    assert len({r["artefact"] for r in rows}) == 12
    for row in rows:
        assert row["artefact"] and row["skills"] and set(row["skills"]) <= skills
        qs = row["questions"]
        assert 6 <= len(qs) <= 10 and len({q["id"] for q in qs}) == len(qs)
        for q in qs:
            assert q["question"] and 2 <= len(q["good_answer"]) <= 4 and all(q["good_answer"])
            assert all(covered(q, "; ".join(q["good_answer"])).values())
            assert not any(covered(q, "unrelated").values())
