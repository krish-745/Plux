"""Rebuild the six source graphs over an authoritative packaged bank without rebuilding bank tuples.

This is a disposable-database rehearsal. It loads the pinned base seed, captures the bank state, rebuilds graph rows from
kg/ source files, restores the base bank rows and bank metadata, then uses the normal strict seed export guard. With
--package-seed, the verified output replaces the packaged graph seed. Output is aggregate-only.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from struct import pack, unpack

ROOT = Path(__file__).resolve().parents[3]
KG = ROOT / "kg"
sys.path[:0] = [str(KG), str(ROOT / "pipeline"), str(ROOT / "kb" / "src")]

BASE_REF = "5539aa8ff29c85603288e727e8c427d2899ed6f7"
T234_REF = "cda887e3aff7601d3a6963336f6bcf71cf7e3ee3"
GRAPHS = ("common", "cs", "me", "econ", "founder", "design")
BANK_TABLES = ("kg_questions", "kg_question_sources", "kg_answers", "kg_answer_grading", "kg_hints")
QUESTION_EDGE_TYPES = {"tests", "derived_from"}
ACTIVE_STAGE = "startup"
ACTIVE_GRAPH = ""


class OverlayError(RuntimeError):
    pass


def mark_stage(stage: str, graph: str = "") -> None:
    global ACTIVE_STAGE, ACTIVE_GRAPH
    ACTIVE_STAGE, ACTIVE_GRAPH = stage, graph


def git_text(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()


def git_bytes(ref: str, path: str) -> bytes:
    return subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=ROOT)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_rows(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows) + "\n]\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def extract_seed(ref: str, dest: Path) -> None:
    prefix = "seed_data/kg/"
    names = git_text("ls-tree", "-r", "--name-only", ref, "--", "seed_data/kg").splitlines()
    files = [name for name in names if name.startswith(prefix) and name.endswith(".json")]
    if not files:
        raise OverlayError("pinned seed is absent")
    for name in files:
        rel = Path(name[len(prefix):])
        if len(rel.parts) != 2 or rel.parts[0] not in GRAPHS:
            raise OverlayError("pinned seed contains an unexpected path")
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git_bytes(ref, name))


def manifest_for(ref: str, version: int) -> dict:
    return json.loads(git_bytes(ref, f"kg/releases/bank_v{version}.json"))


def node_requires(course_rows):
    edges = set()

    def visit(node):
        for required in node.get("requires", []):
            edges.add((node.get("id"), required))
        for child in node.get("children", []):
            visit(child)

    for course in course_rows:
        for topic in course.get("topics", []):
            visit(topic)
    return edges


def t234_removed_edges(ref: str):
    parent = git_text("rev-parse", f"{ref}^")
    paths = git_text("diff", "--name-only", parent, ref, "--", "kg/common/common/courses").splitlines()
    if len(paths) != 2:
        raise OverlayError("T234 input is not the expected two-file graph fix")
    removed, added = set(), set()
    for path in paths:
        before = json.loads(git_bytes(parent, path))
        after = json.loads(git_bytes(ref, path))
        removed |= node_requires([before]) - node_requires([after])
        added |= node_requires([after]) - node_requires([before])
    if len(removed) != 2 or added:
        raise OverlayError("T234 input is not exactly two prerequisite removals")
    return removed


def apply_removed_edges(course_rows, removed):
    present = node_requires(course_rows)
    applied = present & removed

    def visit(node):
        node["requires"] = [required for required in node.get("requires", []) if (node.get("id"), required) not in removed]
        for child in node.get("children", []):
            visit(child)

    for course in course_rows:
        for topic in course.get("topics", []):
            visit(topic)
    if node_requires(course_rows) & removed:
        raise OverlayError("T234 prerequisite removal did not apply")
    return len(applied), len(removed - present)


def configure_graph(graph: str, build, load_pg):
    os.environ["FUNDA_GRAPH"] = graph
    paths = importlib.import_module("paths")
    importlib.reload(paths)
    build.ROOT = KG / graph
    build.COMMON = KG / "common"
    load_pg.GRAPH = graph
    load_pg.ROOT = KG / graph
    load_pg.WORK = paths.WORK
    load_pg.TEXT = paths.WORK / "06_text"


def source_rows(graph: str, removed_edges, base_seed: Path, build, load_pg):
    configure_graph(graph, build, load_pg)
    courses = [json.loads(path.read_text(encoding="utf-8")) for path in build.graph_files("*/courses/*.json").values()]
    removed_applied, removed_absent = apply_removed_edges(courses, removed_edges)
    if graph == "me":
        build.apply_reviewed_prerequisites(courses, KG / "me" / "prerequisite_proposals.jsonl")
    graph_data, _, _, errors = build.build(courses)
    if errors:
        raise OverlayError(f"source graph validation failed ({len(errors)} issues)")
    all_programs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(KG.glob("*/*/program.json"))]
    sources, qfiles, nfiles = build.load_items()
    leaf_ids = {node["id"] for node in graph_data["nodes"] if node["is_leaf"]}
    build.prune_shared(qfiles, nfiles, leaf_ids)
    goals_path = KG / graph / "goals.json"
    goals = read_json(goals_path)
    shared_goals = read_json(KG / "common" / "goals.json") if graph in ("cs", "econ") else []
    data = load_pg.rows(courses, graph_data, all_programs, sources, qfiles, nfiles, goals, shared_goals=shared_goals)
    replace_bank_rows(data, graph, base_seed, sources)
    resource_restored = restore_safe_resources(data, graph, base_seed, sources, load_pg)
    return data, sources, len(graph_data["nodes"]), len(graph_data["edges"]), removed_applied, removed_absent, resource_restored


def replace_bank_rows(data, graph: str, base_seed: Path, sources) -> None:
    folder = base_seed / graph
    questions = read_json(folder / "kg_questions.json")
    source_rows = read_json(folder / "kg_question_sources.json")
    answers = read_json(folder / "kg_answers.json")
    grading = read_json(folder / "kg_answer_grading.json")
    hints = read_json(folder / "kg_hints.json")
    qids = {row["id"] for row in questions}

    data["questions"] = [(r["id"], r["kind"], r.get("source"), r.get("format"), r.get("question_text"),
                           r.get("difficulty"), r.get("stem_id")) for r in questions]
    data["qsources"] = [(r["question_id"], r["sha256"], r.get("exam"), r.get("year"), r.get("number"),
                         r.get("marks"), r.get("paper_marks")) for r in source_rows]
    data["answers"] = [(r["question_id"], r.get("options"), r["answer"], r.get("solution")) for r in answers]
    data["grading"] = [(r["question_id"], r.get("tolerance"), r.get("log_tolerance"), r.get("distractor_reasons"),
                        r.get("checked_by"), json.dumps(r["source"], ensure_ascii=False) if isinstance(r.get("source"), (dict, list))
                        else r.get("source"), r.get("signals")) for r in grading]
    data["hints"] = [(r["question_id"], r["nudge"], r["step"]) for r in hints]

    old_nodes = read_json(folder / "kg_nodes.json")
    bank_nodes = [row for row in old_nodes if row["id"] in qids]
    data["nodes"] = [row for row in data["nodes"] if row[1] not in ("question", "stem")]
    data["nodes"].extend((r["id"], r["kind"], r.get("origin")) for r in bank_nodes)

    old_edges = read_json(folder / "kg_edges.json")
    data["edges"] = [edge for edge in data["edges"] if edge[2] not in QUESTION_EDGE_TYPES]
    data["edges"].extend((r["src"], r["dst"], r["type"], r.get("w")) for r in old_edges
                         if r["type"] in QUESTION_EDGE_TYPES)

    old_notes = {row["id"]: row for row in read_json(folder / "kg_notes.json")}
    current_notes = {row[0]: row for row in data["notes"]}
    missing_notes = set(old_notes) - set(current_notes)
    note_rows = []
    for note_id, row in current_notes.items():
        old = old_notes.get(note_id)
        if old and old.get("note_text"):
            note_rows.append((row[0], row[1], old["sha256"], row[3], old["note_text"]))
        else:
            note_rows.append(row)
    for note_id in sorted(missing_notes):
        old = old_notes[note_id]
        note_rows.append((note_id, old["name"], old["sha256"], old.get("pages") or [], old.get("note_text")))
        node = next((r for r in old_nodes if r["id"] == note_id), None)
        if node:
            data["nodes"].append((node["id"], node["kind"], node.get("origin")))
    data["notes"] = note_rows
    if missing_notes:
        data["edges"].extend((r["src"], r["dst"], r["type"], r.get("w")) for r in old_edges
                             if r["src"] in missing_notes and r["type"] == "covers")

    source_by_id = {row["id"]: row for row in sources}
    source_sha = {row["id"]: row.get("sha256") for row in sources}
    needed_shas = ({row["sha256"] for row in source_rows}
                   | {source_sha.get(row[2], row[2]) for row in note_rows})
    base_documents = {row["sha256"]: row for row in read_json(folder / "documents.json")}
    document_rows = {row[0]: row for row in data["documents"]}
    for sha in needed_shas:
        document = base_documents.get(sha)
        if document:
            document_rows[sha] = (sha, document.get("title"), document.get("doc_type"),
                                  document.get("course_code"), document.get("page_count"))
        source = source_by_id.get(sha)
        if source and source.get("sha256") != sha:
            raise OverlayError("source identifier collides with a pinned document hash")
        source_by_id.setdefault(sha, {"id": sha, "sha256": sha})
    data["documents"] = list(document_rows.values())
    sources[:] = list(source_by_id.values())


def preserved_bank_nodes(base_seed: Path) -> set[str]:
    preserved = set()
    for graph in GRAPHS:
        for question in read_json(base_seed / graph / "kg_questions.json"):
            preserved.add(question["id"])
            if question.get("stem_id"):
                preserved.add(question["stem_id"])
        for edge in read_json(base_seed / graph / "kg_edges.json"):
            if edge["type"] in QUESTION_EDGE_TYPES:
                preserved.update((edge["src"], edge["dst"]))
    return preserved


def clear_graph_layer(conn, protected_nodes: set[str]) -> None:
    # Keep question tuples, their nodes, and their relationships in place.
    conn.execute("DELETE FROM kg_edges WHERE graph = ANY(%s) AND type <> ALL(%s)",
                 (list(GRAPHS), sorted(QUESTION_EDGE_TYPES)))
    for graph in reversed(GRAPHS):
        conn.execute("DELETE FROM kg_programme_slots WHERE graph = %s", (graph,))
        conn.execute("DELETE FROM kg_nodes WHERE graph = %s AND NOT (id = ANY(%s))",
                     (graph, list(protected_nodes)))


def graph_only_rows(data, protected_nodes: set[str]):
    overlay = dict(data)
    overlay["nodes"] = [row for row in data["nodes"] if row[0] not in protected_nodes]
    for key in ("questions", "qsources", "answers", "grading", "hints"):
        overlay[key] = []
    for key in ("courses", "topics", "skills", "goals", "notes", "resources"):
        overlay[key] = [row for row in data.get(key, []) if row[0] not in protected_nodes]
    overlay["edges"] = [row for row in data["edges"] if row[2] not in QUESTION_EDGE_TYPES]
    return overlay


def upsert_protected_graph_rows(conn, data, sources, protected_nodes: set[str], common_ids: set[str], graph: str):
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO documents (sha256, title, doc_type, course_code, page_count, bucket)"
                        " VALUES (%s, %s, %s, %s, %s, 'kg_seed') ON CONFLICT (sha256) DO NOTHING", data["documents"])
    document_ids = dict(conn.execute("SELECT sha256, id FROM documents WHERE sha256 = ANY(%s)",
                                     ([row[0] for row in data["documents"]],)).fetchall()) if data["documents"] else {}
    doc_of = {source["id"]: document_ids[source["sha256"]] for source in sources
              if source.get("sha256") in document_ids}
    by_sha = {source["sha256"]: document_ids[source["sha256"]] for source in sources
              if source.get("sha256") in document_ids}
    shared = common_ids if graph in ("cs", "me", "econ") else set()

    def protected(row):
        return row[0] in protected_nodes and row[0] not in shared

    for row in data["nodes"]:
        if protected(row) and row[1] not in ("question", "stem"):
            updated = conn.execute("UPDATE kg_nodes SET kind=%s, origin=%s WHERE id=%s AND graph=%s",
                                   (row[1], row[2], row[0], graph))
            if updated.rowcount != 1:
                raise OverlayError("protected graph node missing from base")

    specs = (
        ("kg_courses", "id, name, course_code, programmes, semester, course_type, credits, has_lab, url, licence, ltpc, summer",
         [row for row in data.get("courses", []) if protected(row)]),
        ("kg_topics", "id, kind, name", [row for row in data.get("topics", []) if protected(row)]),
        ("kg_skills", "id, name, aliases, course_id, source", [row for row in data.get("skills", []) if protected(row)]),
        ("kg_goals", "id, name", [row for row in data.get("goals", []) if protected(row)]),
        ("kg_notes", "id, name, document_id, pages, note_text",
         [(row[0], row[1], doc_of[row[2]], *row[3:]) for row in data.get("notes", []) if protected(row)]),
        ("kg_resources", "id, name, role, ord, url, licence, document_id, solution_sha256, summary, duration_s, nc, attribution",
         [(*row[:6], by_sha.get(row[6]), *row[7:]) for row in data.get("resources", []) if protected(row)]),
    )
    for table, columns, rows in specs:
        if not rows:
            continue
        names = [column.strip() for column in columns.split(",")]
        assignments = ", ".join(f"{name}=EXCLUDED.{name}" for name in names[1:])
        placeholders = ", ".join("%s" for _ in names)
        statement = (f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) "
                     f"ON CONFLICT (id) DO UPDATE SET {assignments}")
        with conn.cursor() as cur:
            cur.executemany(statement, rows)


def load_graph_only(conn, load_pg, data, sources, protected_nodes: set[str], common_ids: set[str], graph: str):
    graph_data = graph_only_rows(data, protected_nodes)
    clear_graph = load_pg._clear
    load_pg._clear = lambda *_args, **_kwargs: None
    try:
        counts = load_pg.load(conn, graph_data, sources, reset=False, commit=False)
    finally:
        load_pg._clear = clear_graph
    upsert_protected_graph_rows(conn, data, sources, protected_nodes, common_ids, graph)
    return counts

def restore_safe_resources(data, graph: str, base_seed: Path, sources, load_pg) -> tuple[int, int]:
    """Carry forward old resource summaries only when the active rights policy permits the payload."""
    folder = base_seed / graph
    old_rows = read_json(folder / "kg_resources.json")
    if not old_rows:
        return 0, 0
    removed, references = load_pg.reviewed_resource_exceptions(graph)
    current_rows = list(data.get("resources", []))
    current_by_id = {row[0]: i for i, row in enumerate(current_rows)}
    old_nodes = {row["id"]: row for row in read_json(folder / "kg_nodes.json")}
    old_edges = read_json(folder / "kg_edges.json")
    old_documents = {row["sha256"]: row for row in read_json(folder / "documents.json")}
    source_by_id = {row["id"]: row for row in sources}
    document_rows = {row[0]: row for row in data["documents"]}
    restored_summaries = restored_rows = 0

    def keep_source(sha):
        if not sha:
            return
        current = source_by_id.get(sha)
        if current and current.get("sha256") != sha:
            raise OverlayError("source identifier collides with a pinned resource hash")
        source_by_id.setdefault(sha, {"id": sha, "sha256": sha})
        document = old_documents.get(sha)
        if document:
            document_rows[sha] = (sha, document.get("title"), document.get("doc_type"),
                                  document.get("course_code"), document.get("page_count"))

    for old in old_rows:
        rid = old["id"]
        if rid in removed or rid in references:
            continue
        index = current_by_id.get(rid)
        if index is not None:
            row = current_rows[index]
            if old.get("summary") and not row[8]:
                current_rows[index] = (*row[:8], old["summary"], *row[9:])
                keep_source(old.get("sha256"))
                restored_summaries += 1
            continue
        if not old.get("summary"):
            continue
        keep_source(old.get("sha256"))
        current_rows.append((rid, old.get("name"), old.get("role"), old.get("ord"), old.get("url"),
                             old.get("licence"), old.get("sha256"), old.get("solution_sha256"),
                             old.get("summary"), old.get("duration_s"), old.get("nc"), old.get("attribution")))
        node = old_nodes.get(rid)
        if node:
            data["nodes"].append((node["id"], node["kind"], node.get("origin")))
        data["edges"].extend((edge["src"], edge["dst"], edge["type"], edge.get("w"))
                             for edge in old_edges if edge["src"] == rid)
        restored_rows += 1
    data["resources"] = current_rows
    data["documents"] = list(document_rows.values())
    sources[:] = list(source_by_id.values())
    return restored_summaries, restored_rows


def restore_note_parts(conn, graph: str, base_seed: Path) -> None:
    folder = base_seed / graph
    note_ids = [row["id"] for row in read_json(folder / "kg_notes.json")]
    if note_ids:
        conn.execute("DELETE FROM kg_note_parts WHERE note_id = ANY(%s)", (note_ids,))
    parts = read_json(folder / "kg_note_parts.json")
    if parts:
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO kg_note_parts (note_id, ord, pages, part_text) VALUES (%s, %s, %s, %s)",
                            [(r["note_id"], r["ord"], r["pages"], r["part_text"]) for r in parts])


def json_rows(seed: Path, graph: str, table: str):
    return read_json(seed / graph / f"{table}.json")


def digest(value) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()



def normalized_seed_value(value):
    if isinstance(value, str):
        return value.replace("\r\n", "\n").replace("\r", "\n")
    if isinstance(value, list):
        return [normalized_seed_value(item) for item in value]
    if isinstance(value, dict):
        return {key: normalized_seed_value(value[key]) for key in sorted(value)}
    return value


def normalized_seed_payload(seed: Path):
    payload = {}
    for graph in GRAPHS:
        folder = seed / graph
        graph_payload = {}
        if folder.exists():
            for path in sorted(folder.glob("*.json"), key=lambda item: item.name):
                rows = normalized_seed_value(read_json(path))
                if isinstance(rows, list):
                    rows = sorted(rows, key=lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False,
                                                                    separators=(",", ":")))
                graph_payload[path.name] = rows
        payload[graph] = graph_payload
    return payload


def normalized_seed_sha256(seed: Path) -> str:
    return digest(normalized_seed_payload(seed))

def keyed_rows(seed: Path, graph: str, table: str, key: str):
    return {row[key]: row for row in json_rows(seed, graph, table)}


def bank_tuple_fingerprint(seed: Path, version: int):
    tuples = []
    for graph in GRAPHS:
        questions = keyed_rows(seed, graph, "kg_questions", "id")
        nodes = keyed_rows(seed, graph, "kg_nodes", "id")
        docs = keyed_rows(seed, graph, "documents", "sha256")
        sources = keyed_rows(seed, graph, "kg_question_sources", "question_id")
        answers = keyed_rows(seed, graph, "kg_answers", "question_id")
        grading = keyed_rows(seed, graph, "kg_answer_grading", "question_id")
        hints = keyed_rows(seed, graph, "kg_hints", "question_id")
        qedges = [row for row in json_rows(seed, graph, "kg_edges") if row["type"] in QUESTION_EDGE_TYPES]
        by_src = {}
        for row in qedges:
            by_src.setdefault(row["src"], []).append(row)
        for qid, question in questions.items():
            source = sources.get(qid)
            doc = docs.get(source.get("sha256")) if source else None
            tuples.append({"graph": graph, "question": question, "node": nodes.get(qid), "source": source,
                           "document": doc, "answer": answers.get(qid), "grading": grading.get(qid),
                           "hint": hints.get(qid), "relations": sorted(by_src.get(qid, []), key=lambda r: (r["type"], r["dst"])),
                           "version": version})
    tuples.sort(key=lambda row: (row["graph"], row["question"]["id"]))
    return tuples


def bank_table_differences(before: Path, after: Path):
    differences = {}
    for graph in GRAPHS:
        for table, key in (("kg_questions", "id"), ("kg_question_sources", "question_id"), ("kg_answers", "question_id"),
                           ("kg_answer_grading", "question_id"), ("kg_hints", "question_id")):
            a = keyed_rows(before, graph, table, key)
            b = keyed_rows(after, graph, table, key)
            ids = set(a) | set(b)
            changed = sum(a.get(item) != b.get(item) for item in ids)
            if changed:
                differences[f"{graph}/{table}"] = changed
        a_nodes = {r["id"]: r for r in json_rows(before, graph, "kg_nodes") if r["kind"] in ("question", "stem")}
        b_nodes = {r["id"]: r for r in json_rows(after, graph, "kg_nodes") if r["kind"] in ("question", "stem")}
        ids = set(a_nodes) | set(b_nodes)
        changed = sum(a_nodes.get(item) != b_nodes.get(item) for item in ids)
        if changed:
            differences[f"{graph}/question_nodes"] = changed
        a_edges = [r for r in json_rows(before, graph, "kg_edges") if r["type"] in QUESTION_EDGE_TYPES]
        b_edges = [r for r in json_rows(after, graph, "kg_edges") if r["type"] in QUESTION_EDGE_TYPES]
        if sorted(a_edges, key=lambda r: (r["src"], r["dst"], r["type"])) != sorted(
                b_edges, key=lambda r: (r["src"], r["dst"], r["type"])):
            differences[f"{graph}/question_relations"] = len(set(map(str, a_edges)) ^ set(map(str, b_edges)))
    return differences


def float32(value):
    return None if value is None else unpack("!f", pack("!f", float(value)))[0]


def expected_structure(data, graph: str, common_ids: set[str]):
    nodes = [(*row, graph) for row in data["nodes"] if row[1] not in ("question", "stem")]
    edges = [row for row in data["edges"] if row[2] not in QUESTION_EDGE_TYPES]
    if graph in ("cs", "me", "econ"):
        nodes = [row for row in nodes if row[0] not in common_ids]
        edges = [row for row in edges if not (row[0] in common_ids and row[1] in common_ids)]
    nodes.sort(key=lambda row: row[0])
    edges = sorted(((s, d, t, float32(w)) for s, d, t, w in edges), key=lambda row: (row[2], row[0], row[1]))
    return nodes, edges


def actual_structure(seed: Path, graph: str):
    nodes = [tuple(row.get(key) for key in ("id", "kind", "origin", "graph"))
             for row in json_rows(seed, graph, "kg_nodes") if row["kind"] not in ("question", "stem")]
    edges = [row for row in json_rows(seed, graph, "kg_edges") if row["type"] not in QUESTION_EDGE_TYPES]
    edges = sorted(((r["src"], r["dst"], r["type"], float32(r.get("w"))) for r in edges),
                   key=lambda row: (row[2], row[0], row[1]))
    return sorted(nodes, key=lambda row: row[0]), edges


def expected_graph_payload(data, graph: str, common_ids: set[str], sources):
    def rows(key):
        result = list(data[key])
        if graph in ("cs", "me", "econ") and key not in ("documents", "slots"):
            if key == "edges":
                result = [row for row in result if not (row[0] in common_ids and row[1] in common_ids)]
            else:
                result = [row for row in result if row[0] not in common_ids]
        return result

    source_sha = {row["id"]: row.get("sha256") for row in sources}
    nodes = [row for row in rows("nodes") if row[1] not in ("question", "stem")]
    edges = [row for row in rows("edges") if row[2] not in QUESTION_EDGE_TYPES]
    payload = {
        "kg_nodes": [{"id": r[0], "kind": r[1], "origin": r[2], "graph": graph} for r in nodes],
        "kg_edges": [{"src": r[0], "dst": r[1], "type": r[2], "w": float32(r[3])} for r in edges],
        "kg_courses": [dict(zip(("id", "name", "course_code", "programmes", "semester", "course_type", "credits",
                                  "has_lab", "url", "licence", "ltpc", "summer"), r)) for r in rows("courses")],
        "kg_programme_slots": [dict(zip(("programme", "slot", "course_id", "graph"), (*r, graph))) for r in rows("slots")],
        "kg_topics": [dict(zip(("id", "kind", "name"), r)) for r in rows("topics")],
        "kg_skills": [dict(zip(("id", "name", "aliases", "course_id", "source"), r)) for r in rows("skills")],
        "kg_goals": [dict(zip(("id", "name"), r)) for r in rows("goals")],
        "kg_notes": [{"id": r[0], "name": r[1], "sha256": source_sha.get(r[2]), "pages": r[3], "note_text": r[4]}
                     for r in rows("notes")],
        "kg_resources": [{"id": r[0], "name": r[1], "role": r[2], "ord": r[3], "url": r[4], "licence": r[5],
                          "sha256": source_sha.get(r[6]), "solution_sha256": r[7], "summary": r[8], "duration_s": r[9],
                          "nc": r[10], "attribution": r[11]}
                         for r in rows("resources")],
    }
    return {table: sorted(records, key=lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
            for table, records in payload.items()}


def actual_graph_payload(seed: Path, graph: str):
    payload = {}
    for table in ("kg_nodes", "kg_edges", "kg_courses", "kg_programme_slots", "kg_topics", "kg_skills", "kg_goals",
                  "kg_notes", "kg_resources"):
        rows = json_rows(seed, graph, table)
        if table == "kg_nodes":
            rows = [row for row in rows if row["kind"] not in ("question", "stem")]
        elif table == "kg_edges":
            rows = [{**row, "w": float32(row.get("w"))} for row in rows if row["type"] not in QUESTION_EDGE_TYPES]
        payload[table] = sorted(rows, key=lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
    return payload


def graph_payload_mismatches(expected, actual):
    key_fields = {
        "kg_nodes": ("id",), "kg_edges": ("src", "dst", "type"), "kg_courses": ("id",),
        "kg_programme_slots": ("programme", "slot", "course_id"), "kg_topics": ("id",),
        "kg_skills": ("id",), "kg_goals": ("id",), "kg_notes": ("id",), "kg_resources": ("id",),
    }
    result = []
    for table, fields in key_fields.items():
        before = {tuple(row[field] for field in fields): row for row in expected[table]}
        after = {tuple(row[field] for field in fields): row for row in actual[table]}
        keys = set(before) | set(after)
        changed = sum(before.get(key) != after.get(key) for key in keys)
        if changed:
            result.append(f"{table} rows={len(before)}/{len(after)} changed={changed}")
    return result


def capture_bank_metadata(conn):
    return {row[0]: tuple(row[1:]) for row in conn.execute(
        "SELECT id, trust, needs_figure, raw_difficulty, bank_version FROM kg_questions WHERE kind = 'question'")}


def restore_bank_source_documents(conn, base_seed: Path) -> int:
    documents = {}
    for graph in GRAPHS:
        source_shas = {row["sha256"] for row in json_rows(base_seed, graph, "kg_question_sources")}
        graph_documents = keyed_rows(base_seed, graph, "documents", "sha256")
        for sha in source_shas:
            document = graph_documents.get(sha)
            if document is None:
                raise OverlayError("pinned bank source document is missing from the base seed")
            if sha in documents and documents[sha] != document:
                raise OverlayError("pinned bank source document metadata differs between graphs")
            documents[sha] = document
    fields = ("title", "doc_type", "bucket", "department", "course_code", "exam_year", "semester", "exam_kind",
              "page_count")
    with conn.cursor() as cur:
        cur.executemany(
            "UPDATE documents SET title=%s, doc_type=%s, bucket=%s, department=%s, course_code=%s, exam_year=%s, "
            "semester=%s, exam_kind=%s, page_count=%s WHERE sha256=%s",
            [(*(document.get(field) for field in fields), sha) for sha, document in sorted(documents.items())],
        )
    actual = {row[0]: tuple(row[1:]) for row in conn.execute(
        "SELECT sha256, title, doc_type, bucket, department, course_code, exam_year, semester, exam_kind, page_count "
        "FROM documents WHERE sha256 = ANY(%s)", (list(documents),))}
    expected = {sha: tuple(document.get(field) for field in fields) for sha, document in documents.items()}
    if actual != expected:
        raise OverlayError("pinned bank source document metadata could not be restored")
    return len(documents)


def apply_base_fixture_metadata(conn, manifest, version: int):
    conn.execute("UPDATE kg_questions SET bank_version = %s WHERE kind = 'question'", (version,))
    quarantined = manifest.get("g3_receipts", {}).get("quarantined_item_ids", [])
    if quarantined:
        conn.execute("UPDATE kg_questions SET trust = 'proposed' WHERE id = ANY(%s)", (quarantined,))
    conn.execute("INSERT INTO bank_releases (version, sha, manifest) VALUES (%s, %s, %s::jsonb) "
                 "ON CONFLICT (version) DO UPDATE SET sha = EXCLUDED.sha, manifest = EXCLUDED.manifest, loaded_at = now()",
                 (version, manifest["bank_sha"], json.dumps(manifest)))
    return set(quarantined)


def restore_bank_metadata(conn, metadata):
    with conn.cursor() as cur:
        cur.executemany("UPDATE kg_questions SET trust=%s, needs_figure=%s, raw_difficulty=%s, bank_version=%s WHERE id=%s",
                        [(*values, qid) for qid, values in metadata.items()])


def strict_export(conn, load_pg, path: Path):
    try:
        counts = load_pg.export_seed(conn, path)
    except ValueError as exc:
        text = str(exc)
        match = re.search(r"(?:^|\n)([a-z]+)/([a-z_]+): (\d+) missing fields", text)
        if match:
            raise OverlayError(f"strict export blocked at {match.group(1)}/{match.group(2)} ({match.group(3)} fields)") from None
        match = re.search(r"(?:^|\n)([a-z]+)/([a-z_]+): (\d+) resources violate reviewed rights", text)
        if match:
            raise OverlayError(f"strict export blocked at {match.group(1)}/{match.group(2)} ({match.group(3)} rights violations)") from None
        raise OverlayError("strict export blocked by content guard") from None
    return counts


def table_counts(seed: Path):
    return {f"{g}/{table}": len(json_rows(seed, g, table)) for g in GRAPHS for table in BANK_TABLES}


def package_seed(source: Path, target: Path) -> int:
    source_files = {p.relative_to(source).as_posix() for p in source.rglob("*.json")}
    target_files = {p.relative_to(target).as_posix() for p in target.rglob("*.json")}
    if not source_files or source_files != target_files:
        raise OverlayError("verified seed file set does not match the packaged seed")
    for relative in sorted(source_files):
        shutil.copyfile(source / Path(relative), target / Path(relative))
    return len(source_files)


def restore_bank_seed_files(base_seed: Path, target: Path) -> int:
    restored = 0
    for graph in GRAPHS:
        for table in BANK_TABLES:
            source = base_seed / graph / f"{table}.json"
            packaged = target / graph / f"{table}.json"
            if source.exists() != packaged.exists():
                raise OverlayError("pinned bank table file set changed during export")
            if source.exists():
                shutil.copyfile(source, packaged)
                restored += 1
    return restored


def verify_db(conn, base_seed: Path, output: Path, manifest, version: int, quarantined, metadata, expected):
    differences = bank_table_differences(base_seed, output)
    if differences:
        first = next(iter(differences))
        raise OverlayError(f"bank payload changed at {first} ({differences[first]} rows)")
    before_tuples = bank_tuple_fingerprint(base_seed, version)
    after_tuples = bank_tuple_fingerprint(output, version)
    if digest(before_tuples) != digest(after_tuples):
        raise OverlayError("canonical bank tuple fingerprint changed")
    if capture_bank_metadata(conn) != metadata:
        raise OverlayError("question trust/version metadata changed")
    if quarantined:
        held = conn.execute("SELECT count(*) FROM kg_questions WHERE id = ANY(%s) AND trust = 'proposed'", (list(quarantined),)).fetchone()[0]
        present = conn.execute("SELECT count(*) FROM kg_questions WHERE id = ANY(%s)", (list(quarantined),)).fetchone()[0]
        if held != len(quarantined) or present != len(quarantined):
            raise OverlayError(f"quarantine mismatch ({len(quarantined) - held} rows not held)")
    if conn.execute("SELECT sha, manifest FROM bank_releases WHERE version=%s", (version,)).fetchone()[0] != manifest["bank_sha"]:
        raise OverlayError("pinned bank release receipt changed")
    for graph in GRAPHS:
        want_nodes, want_edges = expected[graph][:2]
        got_nodes, got_edges = actual_structure(output, graph)
        if want_nodes != got_nodes or want_edges != got_edges:
            raise OverlayError(f"source graph output mismatch at {graph}")
        actual_payload = actual_graph_payload(output, graph)
        mismatch = graph_payload_mismatches(expected[graph][2], actual_payload)
        if mismatch:
            raise OverlayError(f"source graph table output mismatch at {graph}: " + "; ".join(mismatch))
    return len(before_tuples), digest(before_tuples)


def run(args):
    if not args.apply_disposable:
        raise OverlayError("pass --apply-disposable to reset the named test database")
    import build
    import load_pg
    import release
    from kb.db import connect, migrate

    if Path(release.__file__).resolve() != (KG / "release.py").resolve():
        raise OverlayError("release import escaped this worktree")
    mark_stage("extract")
    with tempfile.TemporaryDirectory(prefix="t126-bank-overlay-", dir=ROOT / "kg" / "review" / "t126") as temp:
        tmp = Path(temp)
        base_seed, output = tmp / "base-seed", tmp / "export"
        extract_seed(args.base_ref, base_seed)
        manifest = manifest_for(args.base_ref, args.base_version)
        removed = t234_removed_edges(args.t234_ref)
        mark_stage("connect")
        conn = connect()
        try:
            info = conn.info
            if (info.host, info.port, info.dbname, info.user) != ("127.0.0.1", 5475, "kb", "kb"):
                raise OverlayError("DATABASE_URL is not the authorized disposable endpoint")
            mark_stage("migrate")
            migrate(conn)
            mark_stage("load_base")
            load_pg.load_seed(conn, base_seed, reset=True)
            mark_stage("pin_bank_metadata")
            quarantined = apply_base_fixture_metadata(conn, manifest, args.base_version)
            initial_meta = capture_bank_metadata(conn)
            initial_question_count = len(initial_meta)
            # Replace graph-owned rows while preserving the loaded bank tuples and question relations.
            protected_nodes = preserved_bank_nodes(base_seed)
            conn.commit()
            clear_graph_layer(conn, protected_nodes)

            expected = {}
            source_counts = {}
            removed_applied = removed_absent = 0
            resource_summaries_restored = resource_rows_restored = 0
            for graph in GRAPHS:
                mark_stage("source_rows", graph)
                data, sources, node_count, edge_count, applied, absent, resource_restore = source_rows(
                    graph, removed, base_seed, build, load_pg)
                if graph == "common":
                    removed_applied, removed_absent = applied, absent
                resource_summaries_restored += resource_restore[0]
                resource_rows_restored += resource_restore[1]
                mark_stage("load_graph", graph)
                common_ids = {row[0] for row in conn.execute("SELECT id FROM kg_nodes WHERE graph='common'")} if graph != "common" else set()
                expected[graph] = (*expected_structure(data, graph, common_ids),
                                   expected_graph_payload(data, graph, common_ids, sources))
                counts = load_graph_only(conn, load_pg, data, sources, protected_nodes, common_ids, graph)
                source_counts[graph] = (node_count, edge_count, counts)
                mark_stage("restore_note_parts", graph)
                restore_note_parts(conn, graph, base_seed)
            mark_stage("restore_bank_source_metadata")
            bank_source_documents = restore_bank_source_documents(conn, base_seed)
            mark_stage("verify_bank_metadata")
            if capture_bank_metadata(conn) != initial_meta:
                raise OverlayError("graph overlay changed question trust/version metadata")
            conn.commit()

            shutil.copytree(base_seed, output)
            mark_stage("strict_export")
            exported = strict_export(conn, load_pg, output)
            bank_files_restored = restore_bank_seed_files(base_seed, output)
            mark_stage("compare_export")
            bank_count, bank_hash = verify_db(conn, base_seed, output, manifest, args.base_version,
                                              quarantined, initial_meta, expected)
            exported_counts = table_counts(output)

            # A second load from the produced seed checks that the packaged output is self-contained.
            mark_stage("clean_reload")
            load_pg.load_seed(conn, output, reset=True)
            apply_base_fixture_metadata(conn, manifest, args.base_version)
            if capture_bank_metadata(conn) != initial_meta:
                raise OverlayError("clean reload changed question trust/version metadata")
            second = tmp / "reload-export"
            shutil.copytree(output, second)
            mark_stage("reload_export")
            strict_export(conn, load_pg, second)
            restore_bank_seed_files(base_seed, second)
            if digest(bank_tuple_fingerprint(output, args.base_version)) != digest(bank_tuple_fingerprint(second, args.base_version)):
                raise OverlayError("clean reload changed canonical bank tuples")
            for graph in GRAPHS:
                if actual_structure(output, graph) != actual_structure(second, graph):
                    raise OverlayError(f"clean reload changed graph output at {graph}")
            first_seed_hash = normalized_seed_sha256(output)
            final_hash = normalized_seed_sha256(second)
            if first_seed_hash != final_hash:
                raise OverlayError("clean reload changed normalized seed payload")
            if args.package_seed:
                mark_stage("package_seed")
                packaged_files = package_seed(second, ROOT / "seed_data" / "kg")
                print(f"packaged_seed=verified files={packaged_files} normalized_sha256={final_hash}")
            print(f"base_ref={args.base_ref} base_bank_sha={manifest['bank_sha']}")
            print(f"t234_reviewed_removals={len(removed)} source_applied={removed_applied} source_already_absent={removed_absent}")
            print(f"rights_approved_resource_summary_restores={resource_summaries_restored} resource_rows_retained={resource_rows_restored}")
            print(f"bank_source_documents_restored={bank_source_documents}")
            print(f"pinned_bank_table_files_restored={bank_files_restored}")
            print(f"graphs={len(GRAPHS)} structural_match=pass bank_questions={bank_count} bank_tuple_sha256={bank_hash}")
            print(f"bank_version={args.base_version} questions={initial_question_count} quarantine_held={len(quarantined)}")
            print(f"strict_export=pass clean_reload=pass reproducible_seed_sha256={final_hash}")
            print("aggregate_table_counts=" + json.dumps(exported_counts, sort_keys=True, separators=(",", ":")))
        finally:
            conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", default=BASE_REF)
    parser.add_argument("--base-version", type=int, default=53)
    parser.add_argument("--t234-ref", default=T234_REF)
    parser.add_argument("--apply-disposable", action="store_true")
    parser.add_argument("--package-seed", action="store_true",
                        help="replace the packaged seed after strict export and clean-reload verification")
    args = parser.parse_args()
    try:
        run(args)
    except OverlayError as exc:
        print(f"overlay=FAIL reason={exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        graph = f" graph={ACTIVE_GRAPH}" if ACTIVE_GRAPH else ""
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        location = f"{Path(frame.filename).name}:{frame.lineno}:{frame.name}"
        print(f"overlay=FAIL stage={ACTIVE_STAGE}{graph} error_type={type(exc).__name__} at={location}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
