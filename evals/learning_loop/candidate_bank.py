"""Stage draft question rows for a learner-loop counterfactual in a disposable database."""
from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from math import isclose

from evals.learning_loop.database import is_replay_database
from kg.release import g1


def _validate_database(cursor) -> int:
    test_db = os.environ.get("P1_TEST_DB", "")
    if not os.environ.get("P1_TEST_DB_ADMIN") or not (test_db.startswith("funda_test_") or is_replay_database(test_db)):
        raise ValueError("Set the disposable PostgreSQL admin DSN and a test database name")
    cursor.execute("SELECT current_database() AS name, max(version) AS bank_version FROM bank_releases")
    active = cursor.fetchone()
    if active["name"] != test_db or active["bank_version"] is None:
        raise ValueError("Connect to the seeded disposable database before staging candidates")
    return active["bank_version"]


@contextmanager
def staged_generated_questions(items: list[dict], *, graph: str) -> Iterator[int]:
    """Temporarily assume bank admission for a scoped replay after verifying keys and shape."""
    from prototype.api import db, grading

    if not items:
        raise ValueError("At least one generated question is required")
    ids = {item["id"] for item in items}
    if len(ids) != len(items) or not all(qid.startswith("g_") for qid in ids):
        raise ValueError("The draft bank needs distinct generated question IDs")
    for item in items:
        key = grading.parse_key(item["format"], item["answer"], item.get("options"))
        checks = g1({**item, "kind": "question"}, item)
        if checks or not key.gradable or item.get("needs_figure"):
            raise ValueError(f"{item['id']} is not a gradable, figure-free objective question ({checks})")
        solution = item.get("solution")
        if not isinstance(solution, str) or not solution.strip():
            raise ValueError(f"{item['id']} needs a worked solution")
        tags = item["tests"]
        weights = {tag["skill"]: tag["w"] for tag in tags}
        if (len(weights) != len(tags) or any(not 0 < w <= 1 for w in weights.values())
                or not isclose(sum(weights.values()), 1.0)):
            raise ValueError(f"{item['id']} needs distinct skill tags with positive weights summing to one")

    skills = sorted({tag["skill"] for item in items for tag in item["tests"]})
    with db.cursor() as cursor, cursor.connection.transaction():
        version = _validate_database(cursor)
        cursor.execute("SELECT id FROM kg_skills WHERE id = ANY(%s)", (skills,))
        if {row["id"] for row in cursor.fetchall()} != set(skills):
            raise ValueError("Every draft question needs to test an existing graph skill")
        cursor.executemany(
            "INSERT INTO kg_nodes (id, kind, origin, graph) VALUES (%s, 'question', 'internal', %s)",
            [(item["id"], graph) for item in items],
        )
        cursor.executemany(
            "INSERT INTO kg_questions (id, kind, source, format, question_text, difficulty, trust, "
            "needs_figure, bank_version) VALUES (%s, 'question', 'generated', %s, %s, 3, 'machine-checked', false, %s)",
            [(item["id"], item["format"], item["question_text"], version) for item in items],
        )
        cursor.executemany(
            "INSERT INTO kg_answers (question_id, options, answer, solution) VALUES (%s, %s, %s, %s)",
            [(item["id"], item.get("options"), item["answer"], item["solution"]) for item in items],
        )
        cursor.executemany(
            "INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, 'tests', %s)",
            [(item["id"], tag["skill"], tag["w"]) for item in items for tag in item["tests"]],
        )
    try:
        yield len(items)
    finally:
        with db.cursor() as cursor, cursor.connection.transaction():
            _validate_database(cursor)
            cursor.execute("DELETE FROM kg_nodes WHERE id = ANY(%s)", (sorted(ids),))
