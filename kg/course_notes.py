"""Synchronize project-authored course notes into the packaged course graphs."""

import argparse
import json
from pathlib import Path

from kg import load_pg

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed_data" / "kg" / "cs"
COURSE_GRAPHS = ("cs", "me", "econ")
KEYS = {
    "documents": ("sha256",),
    "kg_nodes": ("id",),
    "kg_notes": ("id",),
    "kg_edges": ("src", "dst", "type"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def course_rows(seed, graph="cs"):
    courses = {row["course_code"] for row in read_json(seed / "kg_courses.json")}
    courses.update(
        row["id"] for row in read_json(seed / "kg_nodes.json")
        if row["kind"] == "area" and row["origin"] == "external" and row["graph"] == graph
    )
    skill_courses = {row["id"]: row["course_id"] for row in read_json(seed / "kg_skills.json")}
    sources, files, text = load_pg.bank_notes(graph=graph)
    by_source = {row["id"]: row for row in sources}
    tables = {table: [] for table in KEYS}
    for notes in files.values():
        for note in notes:
            course = note["course_id"]
            if not course:
                continue
            note_id = note["id"]
            links = note["covers"]
            if course not in courses or not links or any(skill_courses.get(link["skill"]) != course for link in links):
                raise ValueError(f"{note_id} has a course or skill outside the declared course")
            source = by_source[note["from_source"]]
            tables["documents"].append({
                "sha256": source["sha256"], "title": source["label"], "doc_type": source["kind"],
                "bucket": "kg_seed", "department": None, "course_code": course, "exam_year": None,
                "semester": None, "exam_kind": None, "page_count": None,
            })
            tables["kg_nodes"].append({"id": note_id, "kind": "note", "origin": "internal", "graph": graph})
            tables["kg_notes"].append({
                "id": note_id, "name": note["title"], "sha256": source["sha256"],
                "pages": [], "note_text": text[note_id],
            })
            for link in links:
                tables["kg_edges"].append({"src": note_id, "dst": link["skill"], "type": "covers", "w": link["w"]})
    return tables


def additions(path, rows, fields):
    indexed = {tuple(row[field] for field in fields): row for row in read_json(path)}
    output = []
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in indexed and indexed[key] != row:
            raise ValueError(f"{path.name}{key} differs from its authored source. Use a new ID for revised content.")
        if key not in indexed:
            output.append(row)
            indexed[key] = row
    return output


def synchronize(seed, check, graph="cs"):
    tables = {table: additions(seed / f"{table}.json", rows, KEYS[table])
              for table, rows in course_rows(seed, graph).items()}
    for table, extra in tables.items():
        if extra and not check:
            path = seed / f"{table}.json"
            prefix = path.read_text(encoding="utf-8").rstrip().removesuffix("]").rstrip()
            separator = "\n" if prefix == "[" else ",\n"
            payload = ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in extra)
            path.write_text(f"{prefix}{separator}{payload}\n]\n", encoding="utf-8")
    print("Course note seed rows pending" if check else "Course note seed rows added", {
        table: len(rows) for table, rows in tables.items()
    })
    return int(check and any(tables.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report missing or changed seed rows without editing files")
    parser.add_argument("--graph", choices=COURSE_GRAPHS, action="append", help="select graphs (default: all course graphs)")
    args = parser.parse_args()
    graphs = args.graph or COURSE_GRAPHS
    results = [synchronize(SEED.parent / graph, args.check, graph) for graph in graphs]
    return max(results)


if __name__ == "__main__":
    raise SystemExit(main())
