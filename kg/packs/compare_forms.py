"""Compare original mock form metadata from v37 with current v51 runtime forms."""
import json
import subprocess

from bank.mocks.build import build_form
from bank.mocks.supply import load_supply
from kg.packs.build import ROOT, release_info

V37 = "a7034dca"
GOALS = {"gate": "goal_gate_cs", "quant": "goal_quant"}


def metadata(form):
    sections = [
        {"name": section["name"], "items": len(section["items"]),
         "marks": sum(item["marks"] for item in section["items"])}
        for section in form["sections"]
    ]
    ids = {item["id"] for section in form["sections"] for item in section["items"]}
    return sections, ids


def compare():
    supply = load_supply(release_info()[1])
    results = {}
    for name, goal in GOALS.items():
        results[name] = []
        for index in range(1, 4):
            path = f"bank/mocks/out/{name}_form_{index}.json"
            old = json.loads(subprocess.check_output(["git", "show", f"{V37}:{path}"], cwd=ROOT))
            current = build_form(goal, index - 1, supply)
            old_sections, old_ids = metadata(old)
            new_sections, new_ids = metadata(current)
            row = {"form": index, "v37": old_sections, "v51": new_sections,
                   "shared_ids": len(old_ids & new_ids), "v51_short_slots": current["short_slots"]}
            if name == "gate":
                old_technical = old["sections"][1]["items"]
                row["v37_engineering_maths_marks"] = sum(
                    item["marks"] for item in old_technical if item["section"] == "Engineering Mathematics"
                )
                row["v37_has_compiler_design"] = any(item["section"] == "Compiler Design" for item in old_technical)
            else:
                row["v37_sprint_seconds"] = old["sections"][0]["time_limit_s"]
                row["v51_sprint_seconds"] = current["sections"][0]["time_limit_s"]
            results[name].append(row)
    return {"v37_commit": V37, "v51_bank_sha": supply.bank_sha, "forms": results}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
