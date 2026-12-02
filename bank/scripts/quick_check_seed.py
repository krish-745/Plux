"""Append the quick-check families using the same row builder as the KG loader.

Run from the repository root with `uv run --project kb python -m bank.scripts.quick_check_seed`.
The PostgreSQL exporter globally sorts its output. This offline adapter preserves the
packaged seed rows and appends only newly generated question material.
"""

import json
from collections import Counter
from unittest.mock import patch

from bank.families.quick_algorithms.gen import FAMILY as ALGORITHMS
from bank.families.quick_ml.gen import FAMILY as ML
from bank.families.quick_model_ops.gen import FAMILY as MODEL_OPS
from bank.families.quick_systems.gen import FAMILY as SYSTEMS
from kg import load_pg
from kg.release import g1, read

FAMILIES = (ALGORITHMS, ML, MODEL_OPS, SYSTEMS)
TABLES = {
    "kg_nodes": "nodes", "kg_questions": "questions", "kg_answers": "answers",
    "kg_answer_grading": "grading", "kg_hints": "hints", "kg_edges": "edges",
}


def seed_rows():
    if load_pg.GRAPH != "cs":
        raise ValueError("quick-check seed rows belong to the cs graph")
    items = load_pg.bank_items()
    ids = {item["id"] for item in items if item["family"] in FAMILIES}
    if not ids:
        raise ValueError("regenerate the quick-check bank outputs first")

    # No imported papers or notes are needed to build the generated-question rows.
    # Keep all generated items visible to the loader so its difficulty ranks retain their reference population.
    with patch.object(load_pg, "_text", return_value={}), patch.object(load_pg, "bank_notes", return_value=([], {}, {})):
        built = load_pg.rows([], {"nodes": [], "edges": []}, [], [], {}, {}, [])
    columns = {table: cols.split(", ") for table, _, cols in load_pg.SEED_TABLES}
    result = {}
    for table, key in TABLES.items():
        tuples = (row for row in built[key] if row[0] in ids)
        if table == "kg_nodes":
            tuples = ((*row, "cs") for row in tuples)
        result[table] = [dict(zip(columns[table], row, strict=True)) for row in sorted(tuples)]
        if Counter(row[columns[table][0]] for row in result[table]) != dict.fromkeys(ids, 1):
            raise ValueError(f"{table} must have exactly one row per generated item")
    for row in result["kg_answer_grading"]:
        if row["source"] is not None:
            row["source"] = json.loads(row["source"])
        if row["checked_by"] in (None, "anchor"):
            raise ValueError(f"missing code receipt for {row['question_id']}")
    answers = {row["question_id"]: row for row in result["kg_answers"]}
    for question in result["kg_questions"]:
        failures = g1(question, answers[question["id"]])
        if failures:
            raise ValueError(f"{question['id']} fails G1: {failures}")
    return result


def append_rows(rows_by_table, folder):
    payloads = {}
    for table, rows in rows_by_table.items():
        key = "src" if table == "kg_edges" else next(iter(rows[0]))
        path = folder / f"{table}.json"
        original = path.read_bytes()
        old = json.loads(original)
        by_id = {row[key]: row for row in rows}
        existing = [row for row in old if row[key] in by_id]
        if existing:
            if {row[key]: row for row in existing} != by_id or len(existing) != len(rows):
                raise ValueError(f"{table} has a partial or conflicting quick-check batch")
            continue
        if not old or not original.endswith(b"\n]\n"):
            raise ValueError(f"{path} is not a nonempty exported seed array")
        appended = ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows).encode()
        payloads[path] = original[:-3] + b",\n" + appended + b"\n]\n"
    if payloads and len(payloads) != len(rows_by_table):
        raise ValueError("refusing a partial quick-check seed batch across tables")
    for path, payload in payloads.items():
        path.write_bytes(payload)
    return len(payloads)


def main():
    rows = seed_rows()
    skills = {row["id"] for graph in ("cs", "common") for row in read(graph, "kg_skills")}
    if any(edge["type"] != "tests" or edge["dst"] not in skills for edge in rows["kg_edges"]):
        raise ValueError("quick-check targets must be existing cs/shared leaf skills")
    files = append_rows(rows, load_pg.SEED / "cs")
    print(f"{len(rows['kg_questions'])} quick-check questions, {files} seed files changed")


if __name__ == "__main__":
    main()
