import json
from pathlib import Path
from bank.scripts.pitch.check import CUES, covers_parts

HERE = Path(__file__).parent
ROOT = HERE.parents[2]

def test_panel_and_scripts():
    data = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    investors, scripts = data["investors"], data["scripts"]
    assert len(investors) == len({x["id"] for x in investors}) == 2
    assert all(x["persona"] and x["cares_about"] and len(x["probes"]) == 5 and all(x["probes"]) for x in investors)
    skills = {x["id"] for x in json.loads((ROOT / "seed_data/kg/founder/kg_skills.json").read_text(encoding="utf-8"))}
    assert len(scripts) == len({x["id"] for x in scripts}) == 10
    for script in scripts:
        assert script["context"] and 3 <= len(script["probes"]) <= 5 and all(script["probes"])
        assert script["skills"] and set(script["skills"]) <= skills

def test_coverage():
    assert len(CUES) == 6
    assert all(covers_parts("Problem customer solution traction revenue ask").values())
    assert not any(covers_parts("unrelated material").values())
    assert not covers_parts("customerly")["customer"]
    assert covers_parts("A PILOT demonstrated evidence")["traction_or_evidence"]
