# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf"]
# ///
"""Inputs for writing a course's skill tree from its syllabus (pipeline/TREES.md).

Usage: FUNDA_GRAPH=me uv run pipeline/prep_trees.py MEX23 [MEX24 ...]
Writes work/<graph>/trees/in/<ALIAS>.json: the course's details from program.json and its stub, its syllabus page text
(real course codes swapped for aliases), and the leaf skills it may `requires` or `ref`: the first year, the IDE pool
and every course of the graph from an earlier semester that already has topics.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from codes import to_alias, to_real  # noqa: E402
from paths import GRAPH, KG, WORK, kg_glob  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SYLLABUS = {"me": REPO / "Internal Scrapped Data/curriculum/ME/b-tech-in-mechanical-engineering.pdf",
            "econ": REPO / "Internal Scrapped Data/curriculum/ES/HSS_BS_in_Economics_Done.pdf"}
OUT = WORK / "trees" / "in"


def syllabus_pages():
    from pypdf import PdfReader
    text = "\n".join(p.extract_text() or "" for p in PdfReader(SYLLABUS[GRAPH]).pages)
    text = re.sub(r"\b([A-Z]{2}) (\d{4})\b", r"\1\2", text)  # "ME 3102" -> "ME3102"
    if GRAPH == "econ":  # some econ pages print a stale number before the current one, or only a stale one
        text = re.sub(r"(Course\s+Number\s+)[A-Z]{2}\d{4}\s+([A-Z]{2}\d{4})", r"\1\2", text).replace("HS4173", "HS4111")
    return text


NUMBER = re.compile(r"Course\s+Number\s+([A-Z]{2}\d{4}(?:\s*/\s*[A-Z]{2}\d{4})?)")


def block(text, real):
    """The course's page(s). Pages come in two layouts ("Course Name, Course Number" or "Course Number, Course Credit,
    Course Title"), so a page starts at its "Course Number" line, or at a "Course Name" just above it, and runs to the
    next page. A code with two pages (one code, two courses) gets both, split by a line of ===."""
    marks, prev = [], 0
    for m in NUMBER.finditer(text):
        s = text.rfind("Course Name", max(prev, m.start() - 200), m.start())  # never back into the previous page
        marks.append((s if s >= 0 else m.start(), re.findall(r"[A-Z]{2}\d{4}", m.group(1))))
        prev = m.end()
    pages = [text[s:(marks[i + 1][0] if i + 1 < len(marks) else None)].strip() for i, (s, codes) in enumerate(marks) if real in codes]
    return "\n\n===\n\n".join(pages)


def leaves(course, path=()):
    """(id, name, topic path) of every leaf in a course file."""
    out = []
    for t in course.get("topics", []):
        out += walk(t, path)
    return out


def walk(n, path):
    if "ref" in n:
        return []
    if "children" not in n:
        return [(n["id"], n["name"], " > ".join(path))]
    return [x for c in n["children"] for x in walk(c, path + (n["name"],))]


def courses():
    return {json.loads(p.read_text(encoding="utf-8"))["course_id"]: (p, json.loads(p.read_text(encoding="utf-8")))
            for p in kg_glob("*/courses/*.json")}


ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8}


def meta_from(alias, syl, program):
    """Course details for a course with no file yet: name, L-T-P-C and semester from its syllabus page."""
    name = re.search(r"Course (?:Name|Title)\s*(.+)", syl)
    ltpc = re.search(r"L-T-P-Cr?\s*:?\s*([\d.]+)\s*-\s*([\d.]+)\s*-\s*([\d.]+)\s*-\s*([\d.]+)", syl)
    if not ltpc:  # econ layout "Course Credit 3-1-0-4"; a stale value may come first on the line, so take the last
        line = re.search(r"Course Credit[^\n]*", syl)
        ltpc = ([*re.finditer(r"(\d+)-(\d+)-(\d+)-([\d.]+)", line.group())] or [None])[-1] if line else None
    sem = re.search(r"Semester\s*(\w+)", syl)
    core = any(alias in cs for cs in program["semesters"].values())
    real = to_real(alias)
    semester = (next((int(s) for s, cs in program["semesters"].items() if alias in cs), None)
                or {"41": 7, "42": 8}.get(real[2:4]) or ORD.get((sem.group(1) if sem else "").lower()))  # ME41xx DEs: sem 7, ME42xx: 8
    credits = float(ltpc.group(4)) if ltpc else None
    return {"course_id": alias, "course_name": name.group(1).strip() if name else "", "course_type": "Core" if core else "DE",
            "semester": semester, "ltpc": "-".join(ltpc.groups()) if ltpc else "",
            "credits": int(credits) if credits and credits.is_integer() else credits}


def main(ids):
    OUT.mkdir(parents=True, exist_ok=True)
    text, allc = syllabus_pages(), courses()
    program = json.loads(next(KG.glob("*/program.json")).read_text(encoding="utf-8"))
    for alias in ids:
        real = to_real(alias)
        syl = block(text, real)
        if not syl:
            print(f"{alias} ({real}): no syllabus page found")
        c = allc[alias][1] if alias in allc else meta_from(alias, syl, program)
        sem = c["semester"]
        known = []
        for cid, (p, other) in allc.items():
            if cid == alias or not other.get("topics"):
                continue
            if p.parent.parent.name in ("common", "ide") or other["semester"] < sem:
                known.append({"course_id": cid, "course_name": other["course_name"],
                              "leaves": [{"id": i, "name": n, "under": u} for i, n, u in leaves(other)]})
        meta = {k: v for k, v in c.items() if k != "topics"}
        (OUT / f"{alias}.json").write_text(json.dumps({"course": meta, "syllabus": to_alias(syl), "known_skills": known},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{alias}: syllabus {len(syl)} chars, {sum(len(k['leaves']) for k in known)} known leaf skills")


if __name__ == "__main__":
    main(sys.argv[1:])
