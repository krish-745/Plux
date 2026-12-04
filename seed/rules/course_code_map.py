"""The graph's X-code -> the real course code, per programme (DQ-02 to DQ-05 need the join).

For each programme view in the graph (kg/<graph>/<programme>/out/graph.json), every course is matched to the
real rows of the same programme in course_columns.jsonl (plus the shared IDE and HSS rows, which carry no
programme) on normalised title, then narrowed by semester and credits. Matching is kept inside one programme,
because two departments' courses with the same title (Fluid Mechanics) are different courses.

Writes course_code_map.csv, one row per (programme, x_code). Status: `matched`, `paired` (a paired first-year code: one graph course, both codes), `ambiguous` (two or more real
codes left) or `unmatched`. Hand calls in course_code_map_overrides.csv win.

    python seed/rules/course_code_map.py
"""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "course_code_map.csv"
OVERRIDES = HERE / "course_code_map_overrides.csv"
FIELDS = ["programme", "x_code", "real_code", "kg_title", "title", "kg_semester", "semester", "kg_credits",
          "credits", "status", "note"]
PROGRAMMES = {
    "cs/cse": "Computer Science and Engineering",
    "cs/aids": "Artificial Intelligence and Data Science",
    "me/me": "Mechanical Engineering",
    "econ/econ": "BS Economics",
}


def norm(title):
    title = (title or "").casefold().replace("&", " and ")
    title = re.sub(r"\b(lab|laboratory)\b", "laboratory", title)
    title = re.sub(r"[^a-z0-9]+", " ", title)
    return " ".join(title.split())


def load_views():
    return {path: json.loads((ROOT / "kg" / path / "out" / "graph.json").read_text(encoding="utf-8"))["courses"]
            for path in PROGRAMMES}


def load_columns():
    with (HERE / "course_columns.jsonl").open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_overrides():
    if not OVERRIDES.exists():
        return {}
    with OVERRIDES.open(encoding="utf-8", newline="") as stream:
        return {(row["programme"], row["x_code"]): row for row in csv.DictReader(stream)}


def status_of(candidates):
    """`paired`: a paired first-year code (CE1101/CE1201); one graph course stands for both codes."""
    if len(candidates) == 1:
        return "matched"
    if not candidates:
        return "unmatched"
    paired = all(re.search(r"paired code|[A-Z]{2}\d{4}/[A-Z]{2}\d{4} taken from the same title", r.get("parse_note") or "")
                 for r in candidates)
    return "paired" if paired and len({norm(r["title"]) for r in candidates}) == 1 else "ambiguous"


def narrow(candidates, keep):
    kept = [c for c in candidates if keep(c)]
    return kept or candidates


def match(columns, views):
    rows = []
    for path, courses in views.items():
        name = PROGRAMMES[path]
        pool = defaultdict(dict)
        for row in columns:
            if row["programme"] in (name, None):
                pool[norm(row["title"])].setdefault(row["course_code"], row)
        for course in courses:
            candidates = list(pool.get(norm(course["course_name"]), {}).values())
            if len(candidates) > 1:
                candidates = narrow(candidates, lambda r: course["semester"] in (r.get("semester") or []))
            if len(candidates) > 1:
                candidates = narrow(candidates, lambda r: r.get("credits") == course.get("credits"))
            rows.append({
                "programme": path,
                "x_code": course["course_id"],
                "real_code": "|".join(sorted(r["course_code"] for r in candidates)),
                "kg_title": course["course_name"],
                "title": "|".join(sorted({r["title"] for r in candidates})),
                "kg_semester": course["semester"],
                "semester": "|".join(sorted({str(s) for r in candidates for s in r.get("semester") or []})),
                "kg_credits": course.get("credits"),
                "credits": "|".join(sorted({str(r.get("credits")) for r in candidates})),
                "status": status_of(candidates),
                "note": "",
            })
    return rows


def apply_overrides(rows, overrides):
    for row in rows:
        call = overrides.get((row["programme"], row["x_code"]))
        if call:
            row["real_code"] = call["real_code"]
            row["status"] = "matched" if call["real_code"] else "no_real_code"
            row["note"] = call.get("note", "")
    return rows


def real_codes_used_twice(rows):
    """Inside one programme, one real code should back one X-code."""
    owners = defaultdict(list)
    for row in rows:
        if row["status"] in ("matched", "paired"):
            owners[(row["programme"], row["real_code"])].append(row["x_code"])
    return {key: codes for key, codes in owners.items() if len(codes) > 1}


def build():
    rows = apply_overrides(match(load_columns(), load_views()), load_overrides())
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["programme"], r["x_code"])))
    return rows


if __name__ == "__main__":
    from collections import Counter

    built = build()
    print(Counter(r["status"] for r in built))
    print("real codes backing two X-codes:", real_codes_used_twice(built))
