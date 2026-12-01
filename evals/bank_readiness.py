"""Report trusted planner quiz coverage and active outside return-check supply."""
from __future__ import annotations

import json
from collections import defaultdict

import psycopg
from psycopg.rows import dict_row

from experiments.prototype_1.realdata import QUICK_FORMATS
from prototype.api import kg_read, outside, pg_graph
from prototype.api.config import get_p1_settings
from prototype.api.engine import PROOF_TRUST
from prototype.api.grading import parse_key

GOALS = {
    "cse": ("GOAL_SDE", "GOAL_AI"),
    "aids": ("GOAL_SDE", "GOAL_AI"),
    "me": ("GOAL_SDE", "GOAL_AI"),
}
REQUIRED_QUESTIONS = 3
COVERAGE_TARGET = 0.60
CORE_WEIGHT = 0.7


def outside_coverage(conn, kg) -> list[dict]:
    """Count eligible return-check supply for resource-backed outside targets."""
    rows = conn.execute(
        """
        SELECT e.dst AS skill, q.id, n.graph, q.format, a.answer, a.options
        FROM kg_edges e JOIN kg_questions q ON q.id = e.src
        JOIN kg_nodes n ON n.id = q.id AND n.kind = 'question'
        JOIN kg_nodes skill ON skill.id = e.dst AND skill.kind = 'skill' AND skill.graph = n.graph
        JOIN kg_answers a ON a.question_id = q.id
        WHERE e.type = 'tests' AND q.kind = 'question' AND NOT q.needs_figure
          AND (q.difficulty IS NULL OR q.difficulty BETWEEN 0 AND 10)
          AND q.bank_version = (SELECT max(version) FROM bank_releases)
          AND q.format IN ('mcq', 'msq', 'numeric') AND q.trust = ANY(%s)
          AND NOT EXISTS (SELECT 1 FROM p1_retired_questions r WHERE r.question_id = q.id)
        """,
        (sorted(PROOF_TRUST),),
    )
    eligible = defaultdict(set)
    for row in rows:
        if outside.check_key(parse_key(row["format"], row["answer"], row["options"])):
            eligible[row["graph"], row["skill"]].add(row["id"])

    results = []
    for goal, graph in sorted(outside.CHECK_GOALS.items()):
        targets = kg.ext_goal_targets.get(goal, {})
        with_resources = [skill for skill in targets if kg.learning.get(skill)]
        priority = [skill for skill in with_resources if targets[skill] >= CORE_WEIGHT]
        for scope, skills in (("with_resources", with_resources), ("with_resources_weight_at_least_0.7", priority)):
            counts = {skill: len(eligible[graph, skill]) for skill in sorted(skills)}
            results.append({
                "goal": goal,
                "graph": graph,
                "scope": scope,
                "targets": len(skills),
                "with_a_return_check": sum(count > 0 for count in counts.values()),
                "with_three_return_checks": sum(count >= REQUIRED_QUESTIONS for count in counts.values()),
                "without_return_check": [skill for skill, count in counts.items() if count == 0],
            })
    return results


def coverage(conn) -> dict:
    rows = conn.execute(
        """
        SELECT q.id, q.format, a.answer, a.options
        FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id
        WHERE q.kind = 'question' AND q.trust = ANY(%s) AND NOT q.needs_figure
          AND a.answer IS NOT NULL
          AND NOT EXISTS (SELECT 1 FROM p1_retired_questions r WHERE r.question_id = q.id)
        """,
        (sorted(PROOF_TRUST),),
    ).fetchall()
    gradable = {row["id"] for row in rows if parse_key(row["format"], row["answer"], row["options"]).gradable}
    results = []
    outside_routes = []
    for programme, goal_ids in GOALS.items():
        # A route should only get credit for quizzes in its own programme view.
        kg, _ = pg_graph.make_world(programme, conn=conn, also=())
        if programme == "cse":
            outside_routes = outside_coverage(conn, kg)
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
        "outside_source": "active bank and directly tested goal skills with learning resources",
        "outside_routes": outside_routes,
    }


def main():
    with psycopg.connect(get_p1_settings().database_url, row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        print(json.dumps(coverage(conn), indent=2))


if __name__ == "__main__":
    main()
