"""T245 row D: the optional-subject chooser's data, kg/upsc/optionals.json.

Input: kg/upsc/data/optionals_official.json (the 48 optionals in the newest UPSC notice, with how many candidates chose each
in the newest annual report; every number carries its source_url). Output: each optional with the campus courses (by their
aliases in kg/, never real codes) that prepare for it, matched on course titles or department prefix. The planner shows
these as "courses you've done or can take that help with this optional"; the student picks (ask-before-acting).
Re-run: uv run --project kb python kg/upsc/make_optionals.py
"""
import glob
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
KG = HERE.parent

# optional -> (title pattern, department prefixes whose whole catalogue counts)
MATCH = {
    "Economics": (r"econom|macro|micro|trade|public finance|development|monetary|financ", ()),
    "Sociology": (r"sociolog|demograph|social change|gender", ()),
    "Psychology": (r"psycholog|human mind|behaviour", ()),
    "Philosophy": (r"ethic|philosoph|thought", ()),
    "Management": (r"manage|entrepreneur|leadership|supply chain|hr ", ()),
    "Commerce and Accountancy": (r"account|corporate finance|financial|wealth", ()),
    "Statistics": (r"statistic|probabilit|econometric|stochastic|data analysis|regression", ()),
    "Mathematics": (r"calculus|linear algebra|differential equation|probabilit|discrete math|real analysis", ("MAX",)),
    "Physics": (r"physics|quantum|electromagnet|thermodynamic|optics", ("PHX",)),
    "Chemistry": (r"chemistr", ("CYX",)),
    "Mechanical Engineering": (r"mechanic|thermo|fluid|machine design|manufactur|heat transfer", ("MEX",)),
    "Electrical Engineering": (r"electric|circuit|power system|signal|control system|electronic", ("EEX", "ECX")),
    "Civil Engineering": (r"structural|geotech|surveying|transportation eng|concrete", ("CEX",)),
    "Law": (r"law|ipr|intellectual property", ()),
    "Political Science and International Relations": (r"political|international relation|governance|public polic", ()),
    "Public Administration": (r"public polic|governance|administration|public finance", ()),
    "Geography": (r"geograph|climate|environment|urban", ()),
    "History": (r"histor", ()),
    "Anthropology": (r"anthropolog|demograph|society", ()),
}


def courses():
    out = {}
    for f in sorted(glob.glob(str(KG / "*" / "**" / "courses" / "*.json"), recursive=True)):
        graph = Path(f).relative_to(KG).parts[0]
        if graph in ("founder", "design", "upsc", "packs"):
            continue
        c = json.loads(Path(f).read_text(encoding="utf-8"))
        if re.fullmatch(r"[A-Z]{2}X\d+", c.get("course_id", "")):
            out[c["course_id"]] = {"id": c["course_id"], "name": c["course_name"], "graph": graph}
    return out


def main():
    cs = courses()
    rows = []
    for o in json.loads((HERE / "data" / "optionals_official.json").read_text(encoding="utf-8")):
        pat, depts = MATCH.get(o["subject"], (None, ()))
        hits = [c for c in cs.values() if (pat and re.search(pat, c["name"], re.I)) or c["id"].startswith(depts or ("~",))]
        rows.append({**o, "campus_courses": sorted(({"id": c["id"], "name": c["name"]} for c in hits), key=lambda c: c["id"]),
                     "matched_by": "course title keywords and department, proposed" if hits else None})
    (HERE / "optionals.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} optionals, {sum(bool(r['campus_courses']) for r in rows)} with campus courses")


if __name__ == "__main__":
    main()
