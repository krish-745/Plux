"""Compare source bytes, graph material and the packaged seed without exporting raw content."""

import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def graph_files(root, ref):
    patterns = ("kg/*/sources.json", "kg/*/ext/sources.json", "kg/*/*/questions/*.json",
                "kg/*/*/notes/*.json", "kg/*/*/resources/*.json")
    if ref:
        paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", ref, "--", "kg"], cwd=root, text=True)
        for path in map(PurePosixPath, paths.splitlines()):
            if any(path.match(pattern) for pattern in patterns):
                raw = subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=root)
                yield path, json.loads(raw)
    else:
        for pattern in patterns:
            for path in sorted(root.glob(pattern)):
                yield path.relative_to(root), read_json(path)


def graph_material(files):
    sources = {}
    items = defaultdict(set)
    for path, data in files:
        graph = path.parts[1]
        if path.name == "sources.json":
            for row in data:
                key = (graph, row["id"])
                sha = row["sha256"]
                if key in sources and sources[key] != sha:
                    raise ValueError(f"Conflicting graph source identity in {graph}")
                sources[key] = sha
            continue
        field = path.parent.name
        sections = ((field, data) if isinstance(data, list) else (field, data.get(field, [])),)
        if field == "questions":
            sections += (("stems", data.get("stems", [])), ("unmatched", data.get("unmatched", [])))
        for group, rows in sections:
            for row in rows:
                kind = row.get("source_kind", group)
                items[group].add((graph, row["id"], row.get("from_source"), row.get("course_id"), kind,
                                  row.get("format"), row.get("year"), row.get("number")))
    return sources, items


def package_material(seed):
    paths = {
        "documents": ("documents", "sha256"),
        "notes": ("kg_notes", "id"),
        "questions": ("kg_questions", "id"),
        "question_sources": ("kg_question_sources", "question_id"),
        "answers": ("kg_answers", "question_id"),
        "resources": ("kg_resources", "id"),
        "courses": ("kg_courses", "course_code"),
    }
    tables = defaultdict(dict)
    for graph in sorted(seed.iterdir()):
        if not graph.is_dir():
            continue
        for name, (table, key) in paths.items():
            for row in read_json(graph / f"{table}.json"):
                tables[name][row[key]] = row
    return tables


def csv_member(archive, member):
    with archive.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)


def archive_digests(archive):
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        if item.is_dir() or any(x in ("__MACOSX", ".DS_Store") or x.startswith("._") for x in path.parts):
            continue
        digest = hashlib.sha256()
        with archive.open(item) as f:
            while block := f.read(1024 * 1024):
                digest.update(block)
        yield digest.hexdigest(), item.file_size, item.filename


def populated(value):
    return isinstance(value, str) and bool(value.strip())


def title_key(title):
    return " ".join(re.findall(r"[a-z0-9]+", (title or "").casefold()))


def seed_item_gap(tables, group, item, kind, source_sha):
    table = "questions" if group in ("stems", "unmatched") else group
    row = tables[table].get(item)
    if row is None:
        return "missing_row"
    if table == "questions" and row["kind"] != ("stem" if group == "stems" else "question"):
        return "wrong_row_kind"
    field = {"questions": "question_text", "notes": "note_text", "resources": "url"}[table]
    if not populated(row.get(field)):
        return "missing_content"
    if table == "questions":
        if group == "stems" or kind == "derived":
            return None
        row = tables["question_sources"].get(item, {})
    if source_sha and row.get("sha256") != source_sha:
        return "source_hash_mismatch"
    return None


def inventory(tables, sources, items, solutions, archive=None, digests=None):
    registered = set(sources.values())
    packaged_documents = set(tables["documents"])
    delivered = defaultdict(set)
    incomplete = defaultdict(set)
    for row in tables["notes"].values():
        (delivered if populated(row["note_text"]) else incomplete)[row["sha256"]].add("note")
    stem_children = defaultdict(list)
    for item, question in tables["questions"].items():
        if question.get("stem_id"):
            stem_children[question["stem_id"]].append(item)
    for item, source in tables["question_sources"].items():
        question = tables["questions"][item]
        status = delivered if populated(question["question_text"]) else incomplete
        status[source["sha256"]].add(question["source"])
    for row in tables["resources"].values():
        if row.get("sha256"):
            status = delivered if populated(row.get("url")) else incomplete
            status[row["sha256"]].add("resource_link")
    solution_hashes = {row["solution_sha256"] for row in tables["resources"].values() if row.get("solution_sha256")}
    for sha in solution_hashes & solutions.keys():
        delivered[sha].add("solution_link")
    linked, unlinked = set(), set()
    omissions = defaultdict(list)
    staged = Counter()
    for group, rows in sorted(items.items()):
        for graph, item, source, course, kind, fmt, year, number in sorted(rows):
            sha = sources.get((graph, source)) or sources.get(("common", source))
            if sha:
                (unlinked if group == "unmatched" else linked).add(sha)
            staged[group] += 1
            gap = seed_item_gap(tables, group, item, kind, sha)
            if gap:
                omission = {"id": item, "graph": graph, "course": course, "kind": kind, "source_sha256": sha,
                            "seed_gap": gap}
                if group == "unmatched":
                    omission.update(format=fmt, exam_year=year, number=number)
                elif group == "stems":
                    omission["dependent_question_ids"] = sorted(stem_children.get(item, ()))
                omissions[group].append(omission)

    absent_documents = registered - packaged_documents
    result = {
        "graph_items": dict(staged),
        "graph_items_missing_from_seed": dict(omissions),
        "registered_source_hashes": len(registered),
        "registered_without_seed_document": len(absent_documents),
        "registered_without_seed_document_by_usage": {
            "linked_item": len(absent_documents & linked),
            "unmatched_item_only": len(absent_documents & (unlinked - linked)),
            "no_direct_item_reference": len(absent_documents - linked - unlinked),
        },
        "seed_document_hashes": len(packaged_documents),
        "external_solution_references": len(solution_hashes),
        "external_solution_links_packaged": len(solution_hashes & solutions.keys()),
    }
    if archive is None:
        return result

    paths_by_sha = defaultdict(set)
    digests_by_path = {}
    scope_files = Counter()
    scope_hashes = defaultdict(set)
    for sha, _, name in digests:
        path = PurePosixPath(name)
        parts = path.parts
        if len(parts) > 2 and "Raw Data(External)" in parts[1]:
            scope = "external"
        elif len(parts) > 2 and "Raw Data(Internal)" in parts[1]:
            scope = "internal"
        else:
            scope = "other"
        paths_by_sha[sha].add(scope)
        digests_by_path[name] = sha
        scope_files[scope] += 1
        scope_hashes[scope].add(sha)

    def stage(sha):
        if sha in delivered:
            return "seed_linked_material"
        if sha in incomplete or sha in packaged_documents:
            return "seed_document_only_or_missing_content"
        if sha in linked:
            return "graph_linked_only"
        if sha in unlinked:
            return "unmatched_questions_only"
        return "registry_only" if sha in registered else "outside_registry"

    manifest_path = next(name for name in archive.namelist()
                         if name.endswith("/_index/manifest.csv") and "Raw Data(Internal)" in name)
    manifest_root = str(PurePosixPath(manifest_path).parent.parent)
    internal = {}
    types = defaultdict(Counter)
    course_titles = defaultdict(set)
    for code, course in tables["courses"].items():
        course_titles[title_key(course["name"])].add(code)
    course_coverage = defaultdict(lambda: defaultdict(Counter))
    for row in csv_member(archive, manifest_path):
        sha = row["sha256"]
        name = str(PurePosixPath(manifest_root) / row["dest_path"])
        location = "recorded_path" if digests_by_path.get(name) == sha else (
            "other_path_same_bytes" if sha in paths_by_sha else "missing_bytes"
        )
        status = "missing_bytes" if location == "missing_bytes" else stage(sha)
        kind = row["resource_type"] or "institute_policy"
        course_code = tables["documents"].get(sha, {}).get("course_code")
        matches = course_titles.get(title_key(row.get("course_title")), set())
        archive_alias = next(iter(matches)) if len(matches) == 1 else None
        if course_code in tables["courses"]:
            course_match = "seed_document"
        elif archive_alias:
            course_code = archive_alias
            course_match = "catalogue_title"
        else:
            course_code = None
            course_match = "ambiguous_title" if matches else "unmapped"
        if course_code:
            course_coverage[course_code][kind][status] += 1
        types[kind][status] += 1
        internal[sha] = {"kind": kind, "stage": status, "location": location,
                         "course_alias": course_code, "archive_title_alias": archive_alias,
                         "course_match": course_match,
                         "seed_roles": sorted(delivered.get(sha, ()))}
    if sum(sum(c.values()) for c in types.values()) != len(internal):
        raise ValueError("Internal manifest repeats a source digest")
    external_manifest = next(name for name in archive.namelist()
                             if name.endswith("/_index/manifest.csv") and "Raw Data(External)" in name)
    external_primary = defaultdict(set)
    external_primary_rows = 0
    external_totals = defaultdict(Counter)
    external_outside_registry = Counter()
    external_placements = 0
    for row in csv_member(archive, external_manifest):
        external_placements += 1
        if row["primary"] != "True":
            continue
        external_primary_rows += 1
        sha = row["sha256"]
        external_primary[sha].add(row["status"])
        status = stage(sha) if sha in scope_hashes["external"] else "missing_bytes"
        external_totals[row["status"]][status] += 1
        if status == "outside_registry":
            external_outside_registry[row["doc_type"]] += 1
    for rows in omissions.values():
        for row in rows:
            row["exact_archive_source"] = row["source_sha256"] in paths_by_sha
    result["archive"] = {
        "payload_files": sum(scope_files.values()),
        "unique_hashes": len(paths_by_sha),
        "files_by_scope": dict(scope_files),
        "unique_hashes_by_scope": {k: len(v) for k, v in scope_hashes.items()},
        "seed_document_hashes_matched": len(packaged_documents & paths_by_sha.keys()),
        "registry_hashes_matched": len(registered & paths_by_sha.keys()),
        "canonical_internal_by_kind": types,
        "canonical_internal_by_course": course_coverage,
        "canonical_internal_sources": internal,
        "canonical_internal_course_alias_conflicts": sum(
            row["archive_title_alias"] is not None and row["course_alias"] != row["archive_title_alias"]
            for row in internal.values()
        ),
        "canonical_external_primary": external_primary_rows,
        "canonical_external_unique_hashes": len(external_primary),
        "canonical_external_hashes_with_multiple_statuses": sum(len(statuses) > 1 for statuses in external_primary.values()),
        "canonical_external_placements": external_placements,
        "canonical_external_by_registry_status": external_totals,
        "canonical_external_outside_registry_by_kind": dict(external_outside_registry),
        "external_solution_hashes_matched": len(solution_hashes & paths_by_sha.keys()),
        "missing_graph_rows_with_exact_archive_bytes": {
            group: sum(row["exact_archive_source"] for row in rows) for group, rows in omissions.items()
        },
        "registry_status": {
            table: dict(Counter(row["status"] for row in csv_member(archive, f"Data/{table}.csv")))
            for table in ("sources", "resources")
        },
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-ref", help="Git ref for the upstream graph, defaults to the working tree")
    parser.add_argument("--archive", type=Path, help="Source ZIP with its internal manifest")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    graph_ref = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{args.graph_ref}^{{commit}}"], cwd=ROOT, text=True,
    ).strip() if args.graph_ref else None
    sources, items = graph_material(graph_files(ROOT, graph_ref))
    tables = package_material(ROOT / "seed_data" / "kg")
    solutions_path = ROOT / "seed_data" / "resource_solutions.json"
    solutions = read_json(solutions_path) if solutions_path.exists() else {}
    if args.archive:
        with ZipFile(args.archive) as archive:
            result = inventory(tables, sources, items, solutions, archive, archive_digests(archive))
    else:
        result = inventory(tables, sources, items, solutions)
    result["graph_ref"] = graph_ref or "working tree"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
