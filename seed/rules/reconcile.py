"""DQ-04: do credits, title and semester agree between the curriculum PDFs and the graph?

    python seed/rules/reconcile.py

Joins course_code_map.csv (X-code -> real code, per programme) to course_columns.jsonl (the PDF side) and
kg/<graph>/<programme>/out/graph.json (the graph side). Writes reconcile.csv: one row per field that
differs. A title counts as the same when course_code_map.norm() makes them equal.
"""

import csv
import json
from pathlib import Path

from course_code_map import HERE, OUT as MAP, PROGRAMMES, ROOT, load_columns, norm

OUT = HERE / "reconcile.csv"
FIELDS = ["programme", "x_code", "real_code", "field", "pdf", "graph", "source", "page"]


def load():
    with MAP.open(encoding="utf-8", newline="") as stream:
        mapping = [r for r in csv.DictReader(stream) if r["status"] in ("matched", "paired")]
    columns = {}
    for row in load_columns():
        columns.setdefault((row["course_code"], row["programme"]), row)
        columns.setdefault((row["course_code"], None), row)
    views = {}
    for path in PROGRAMMES:
        graph = json.loads((ROOT / "kg" / path / "out" / "graph.json").read_text(encoding="utf-8"))
        views[path] = {c["course_id"]: c for c in graph["courses"]}
    return mapping, columns, views


def diffs(mapping, columns, views):
    out = []
    for m in mapping:
        code = m["real_code"].split("|")[0]  # a paired code's rows share title, credits and semesters
        pdf = columns.get((code, PROGRAMMES[m["programme"]])) or columns[(code, None)]
        kg = views[m["programme"]][m["x_code"]]
        checks = {
            "title": (pdf["title"], kg["course_name"], norm(pdf["title"]) == norm(kg["course_name"])),
            "semester": (pdf["semester"], kg["semester"], kg["semester"] in (pdf["semester"] or [])),
            "credits": (pdf["credits"], kg.get("credits"), float(pdf["credits"] or -1) == float(kg.get("credits") or -2)),
        }
        for field, (left, right, same) in checks.items():
            if not same:
                out.append({"programme": m["programme"], "x_code": m["x_code"], "real_code": m["real_code"],
                            "field": field, "pdf": left, "graph": right, "source": pdf["source"], "page": pdf["page"]})
    return out


def build():
    mapping, columns, views = load()
    rows = diffs(mapping, columns, views)
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return {"compared": len(mapping), "differences": len(rows),
            "by_field": {f: sum(r["field"] == f for r in rows) for f in ("title", "semester", "credits")}}


if __name__ == "__main__":
    print(build())
