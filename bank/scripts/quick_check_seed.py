"""Package the quick-check families using the same row builder as the KG loader.

Run from the repository root with `uv run --project kb python -m bank.scripts.quick_check_seed`.
When adding or removing keys, set QUICK_CHECK_SEED_DSN to a PostgreSQL database.
The export uses the C collation independently of the database locale. Replacing an
already ordered batch preserves its existing key positions.
"""

import json
import os
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import psycopg

from bank.common import is_noncs_quick_family, leaf_skills
from bank.families.quick_algorithms.gen import FAMILY as ALGORITHMS
from bank.families.quick_aptitude.gen import FAMILY as APTITUDE
from bank.families.quick_graph_terminology.gen import FAMILY as GRAPH_TERMINOLOGY
from bank.families.quick_ml.gen import FAMILY as ML
from bank.families.quick_model_ops.gen import FAMILY as MODEL_OPS
from bank.families.quick_systems.gen import FAMILY as SYSTEMS
from kg import load_pg
from kg.release import g1, g3_serving_quarantine

# Mixed non-CS chunks are selected separately after routing each item to its graph.
CHUNKED = tuple(sorted(
    path.stem
    for path in (Path(__file__).resolve().parents[1] / "out").glob("quick_*_c[0-9][0-9].jsonl")
    if not is_noncs_quick_family(path.stem)
))
FAMILIES = (ALGORITHMS, APTITUDE, GRAPH_TERMINOLOGY, ML, MODEL_OPS, SYSTEMS, *CHUNKED)
TABLES = {
    "kg_nodes": "nodes", "kg_questions": "questions", "kg_answers": "answers",
    "kg_answer_grading": "grading", "kg_hints": "hints", "kg_edges": "edges",
}
COLUMNS = {table: cols.split(", ") for table, _, cols in load_pg.SEED_TABLES}


def seed_rows(graph, items, ids):
    if not ids:
        return {table: [] for table in TABLES}

    # No imported papers or notes are needed to build the generated-question rows.
    # Keep all generated items visible to the loader so its difficulty ranks retain their reference population.
    work = load_pg.WORK.parent / ("cs" if graph == "common" else graph)
    with (
        patch.multiple(load_pg, GRAPH=graph, ROOT=load_pg.HERE / graph, WORK=work),
        patch.object(load_pg, "bank_items", return_value=items),
        patch.object(load_pg, "_text", return_value={}),
        patch.object(load_pg, "bank_notes", return_value=([], {}, {})),
    ):
        built = load_pg.rows([], {"nodes": [], "edges": []}, [], [], {}, {}, [])
    result = {}
    for table, key in TABLES.items():
        tuples = (row for row in built[key] if row[0] in ids)
        if table == "kg_nodes":
            tuples = ((*row, graph) for row in tuples)
        columns = COLUMNS[table]
        result[table] = [dict(zip(columns, row, strict=True)) for row in sorted(tuples)]
        if Counter(row[columns[0]] for row in result[table]) != dict.fromkeys(ids, 1):
            raise ValueError(f"{table} must have exactly one row per generated item")
    for edge in result["kg_edges"]:
        if edge["type"] != "tests" or edge["dst"] not in leaf_skills(graph):
            raise ValueError(f"{edge['src']}: quick-check target must be a {graph} leaf skill")
        weight = edge["w"]
        if isinstance(weight, float) and weight.is_integer():
            # PostgreSQL row_to_json renders integral float8 values without a decimal point.
            edge["w"] = int(weight)
    for row in result["kg_answer_grading"]:
        if isinstance(row["tolerance"], float) and row["tolerance"].is_integer():
            row["tolerance"] = int(row["tolerance"])  # same PostgreSQL rendering as edge weights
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


def order_key(table, row):
    if table == "kg_edges":
        return row["type"], row["src"], row["dst"]
    if table == "kg_questions":
        return "0" if row["kind"] == "stem" else "1", row["id"]
    return (next(iter(row.values())),)


def export_order(retained, additions, conn):
    candidates = [*retained, *additions]
    columns = tuple(map(list, zip(*(order for order, _ in candidates), strict=True)))
    args = ", ".join(["%s::text[]"] * len(columns))
    names = [f"key_{i}" for i in range(len(columns))]
    order = ", ".join(f'{name} COLLATE "C"' for name in names)
    indexes = [row[0] - 1 for row in conn.execute(
        f"SELECT ordinality FROM unnest({args}) WITH ORDINALITY AS sort_keys({', '.join(names)}, ordinality)"
        f" ORDER BY {order}, ordinality",
        columns,
    )]
    if [i for i in indexes if i < len(retained)] != list(range(len(retained))):
        raise ValueError("non-quick rows are out of bytewise export order")
    return [candidates[i][1] for i in indexes]


def package_rows(rows_by_table, folder, conn):
    payloads = {}
    for table, rows in rows_by_table.items():
        key = COLUMNS[table][0]
        path = folder / f"{table}.json"
        original = path.read_bytes()
        if not rows and b"g_quick_" not in original:
            continue
        if original == b"[]\n":
            lines = ()
        elif original.startswith(b"[\n") and original.endswith(b"\n]\n"):
            lines = original[2:-3].split(b",\n")
        else:
            raise ValueError(f"{path} is not an exported seed array")
        retained = []
        existing = {}
        order_and_rows = []
        for line in lines:
            row = json.loads(line)
            order = order_key(table, row)
            if row[key].startswith("g_quick_"):
                if order in existing:
                    raise ValueError(f"{table} contains duplicate quick-check keys")
                existing[order] = line
            else:
                retained.append((order, line))
            order_and_rows.append((order, line))
        additions = {order_key(table, row): json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()
                     for row in rows}
        if any(not row[key].startswith("g_quick_") for row in rows):
            raise ValueError(f"{table} includes a non-quick addition")
        if conn is not None and (retained or additions):
            arranged = export_order(retained, list(additions.items()), conn)
        elif conn is not None:
            arranged = []
        elif existing.keys() == additions.keys():
            arranged = [additions.get(order, line) for order, line in order_and_rows]
        else:
            raise ValueError(f"{table}: set QUICK_CHECK_SEED_DSN to order the changed keys")
        payload = b"[\n" + b",\n".join(arranged) + b"\n]\n" if arranged else b"[]\n"
        if payload != original:
            payloads[path] = payload
    return payloads


def main():
    quarantine = g3_serving_quarantine()
    by_graph = {}
    for graph in load_pg.SEED_ORDER:
        items = load_pg.bank_items(graph)
        ids = {item["id"] for item in items
               if item["family"] in FAMILIES or is_noncs_quick_family(item["family"])} - quarantine
        by_graph[graph] = seed_rows(graph, items, ids)
    questions = sum(len(rows["kg_questions"]) for rows in by_graph.values())
    if not questions:
        raise ValueError("regenerate the quick-check bank outputs first")

    dsn = os.environ.get("QUICK_CHECK_SEED_DSN")
    payloads = {}
    with psycopg.connect(dsn) if dsn else nullcontext() as conn:
        for graph, rows in by_graph.items():
            payloads.update(package_rows(rows, load_pg.SEED / graph, conn))
    for path, payload in payloads.items():
        path.write_bytes(payload)
    print(f"{questions} quick-check questions, {len(payloads)} seed files changed")


if __name__ == "__main__":
    main()
