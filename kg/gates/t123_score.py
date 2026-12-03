"""Measure the T123 release queues using the packaged-seed audit."""

import argparse
import json
from collections import defaultdict

from evals import data_quality
from kg import release


def inventory():
    seed = data_quality.load_seed()
    judged = {
        question["id"]: (tier, failures, code_key)
        for graph in seed
        for question, failures, code_key, _, tier in release.judge(graph)
    }
    followup = data_quality.pyq_evidence(seed, judged)
    questions = {
        question["id"]: question
        for graph in seed.values()
        for question in graph["kg_questions"]
    }
    year_ids = [
        row["question_id"]
        for graph in seed.values()
        for row in graph["kg_question_sources"]
        if not row.get("year") and questions[row["question_id"]]["source"] == "pyq"
    ]
    if len(year_ids) != len(set(year_ids)):
        raise ValueError("Exam-year queue has duplicate question IDs. Score source rows by locator.")
    if len(year_ids) != followup["question_locators"]["pyqs_without_year"]:
        raise ValueError("Exam-year queue disagrees with the repository audit.")
    queues = {"exam_year": sorted(year_ids), **followup["pyq_review_ids"]}
    for name in ("objective_with_stored_key", "key_only", "missing_context"):
        queues.setdefault(name, [])
    return seed, judged, queues


def goal_membership(seed):
    """Follow each goal graph's needs and tests edges, regardless of current trust."""
    goals = {}
    for graph in seed.values():
        items_by_unit = defaultdict(set)
        units_by_goal = defaultdict(set)
        for edge in graph["kg_edges"]:
            if edge["type"] == "tests":
                items_by_unit[edge["dst"]].add(edge["src"])
            elif edge["type"] == "needs":
                units_by_goal[edge["src"]].add(edge["dst"])
        for goal in graph["kg_goals"]:
            key = goal["id"]
            goals[key] = set().union(*(items_by_unit[unit] for unit in units_by_goal[key]))
    return goals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    _, manifest_path = release.latest()
    package = data_quality.read_json(manifest_path)
    seed, _, queues = inventory()
    digest = release.bank_sha(sorted(seed))
    if digest != package["bank_sha"]:
        raise ValueError("Packaged seed differs from the current bank manifest.")
    print(json.dumps({
        "release": package["version"],
        "bank_sha": digest,
        "queues": {name: len(items) for name, items in queues.items()},
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
