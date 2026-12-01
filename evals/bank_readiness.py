"""Report trusted, gradable quiz coverage in the loaded planner graph."""
from __future__ import annotations

import json
from collections import defaultdict

import psycopg
from psycopg.rows import dict_row

from experiments.prototype_1.realdata import QUICK_FORMATS
from prototype.api import kg_read, pg_graph
from prototype.api.config import get_p1_settings
from prototype.api.engine import PROOF_TRUST
from prototype.api.grading import parse_key

GOALS = {
    "cse": ("GOAL_SDE", "GOAL_AI"),
    "aids": ("GOAL_SDE", "GOAL_AI"),
    "me": ("GOAL_SDE",),
}
REQUIRED_QUESTIONS = 3
COVERAGE_TARGET = 0.60
CORE_WEIGHT = 0.7


def coverage(conn) -> dict:
    rows = conn.execute(
        """
        SELECT q.id, q.format, a.answer, a.options
        FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
        WHERE q.kind = 'question' AND q.trust = ANY(%s) AND NOT q.needs_figure
          AND a.answer IS NOT NULL
        """,
        (sorted(PROOF_TRUST),),
    ).fetchall()
    gradable = {row["id"] for row in rows if parse_key(row["format"], row["answer"], row["options"]).gradable}
    results = []
    for programme, goal_ids in GOALS.items():
        # A route should only get credit for quizzes in its own programme view.
        kg, _ = pg_graph.make_world(programme, conn=conn, also=())
        quick_quizzes = defaultdict(set)
        all_quizzes = defaultdict(set)
        for resource in kg.resources.values():
            question_id = kg_read.question_id(resource.id)
            if resource.activity != "quiz_item" or question_id not in gradable:
                continue
            all_quizzes[resource.micro].add(question_id)
            if resource.format in QUICK_FORMATS:
                quick_quizzes[resource.micro].add(question_id)
        for gid in goal_ids:
            goal = kg.goals[gid]
            high_weight = [topic for topic in goal.targets if goal.weights.get(topic, 0) >= CORE_WEIGHT]
            for scope, topics in (("all_targets", goal.targets), ("weight_at_least_0.7", high_weight)):
                total = len(topics)
                ready = sum(len(quick_quizzes[topic]) >= REQUIRED_QUESTIONS for topic in topics)
                results.append({
                    "programme": programme,
                    "goal": gid,
                    "scope": scope,
                    "targets": total,
                    "with_three_quick_quizzes": ready,
                    "with_three_quizzes_any_format": sum(
                        len(all_quizzes[topic]) >= REQUIRED_QUESTIONS for topic in topics
                    ),
                    "quick_coverage": ready / total if total else None,
                    "at_coverage_target": ready >= total * COVERAGE_TARGET if total else None,
                })
    return {
        "source": "programme-scoped PostgreSQL planner graph",
        "quick_formats": list(QUICK_FORMATS),
        "minimum_trust": sorted(PROOF_TRUST),
        "required_questions": REQUIRED_QUESTIONS,
        "target": COVERAGE_TARGET,
        "routes": results,
    }


def main():
    with psycopg.connect(get_p1_settings().database_url, row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        print(json.dumps(coverage(conn), indent=2))


if __name__ == "__main__":
    main()
