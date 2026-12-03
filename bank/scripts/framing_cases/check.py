"""Deterministic scoring for the structured problem-framing task."""

import json
from collections.abc import Mapping
from pathlib import Path

HERE = Path(__file__).parent
TAGS = ("pain", "noise", "feature_request", "outlier")
MIN_CITATIONS = 2


def load_cases():
    return [
        case
        for path in sorted(HERE.glob("cases_*.json"))
        for case in json.loads(path.read_text(encoding="utf-8"))
    ]


def student_case(case):
    """Return the prompt and options without the scoring key."""
    prompt = {
        field: case[field]
        for field in (
            "id", "title", "situation", "goal_ids", "skill_ids",
            "notes", "segment_options", "need_options",
        )
    }
    prompt["practice"] = {
        "prompt": "Reword your checked statement in your own words.",
        "scored": False,
    }
    return prompt


def _matches_problem_statement(case, statement):
    key = case["answer_key"]
    need = statement.get("need")
    # Only an authored need option ID can fill this slot.
    if not isinstance(need, str) or need not in case["need_options"] or need != key["need"]:
        return False
    if statement.get("user") != key["segment"]:
        return False
    citations = statement.get("note_ids")
    if not isinstance(citations, list) or any(not isinstance(note, str) for note in citations):
        return False
    offered = {note["id"] for note in case["notes"]}
    supporting = set(key["support_note_ids"]) & offered
    distinct = set(citations)
    return (
        len(citations) == len(distinct)
        and len(distinct) >= MIN_CITATIONS
        and distinct <= supporting
        and all(key["tags"].get(note) == "pain" for note in distinct)
    )


def score(case, answer):
    """Return independent step scores on a 0 to 1 scale."""
    key = case["answer_key"]
    answer = answer if isinstance(answer, Mapping) else {}
    tags = answer.get("tags")
    tags = tags if isinstance(tags, Mapping) else {}
    statement = answer.get("problem_statement")
    return {
        "tags": sum(tags.get(note) == label for note, label in key["tags"].items()) / len(key["tags"]),
        "segment": float(answer.get("segment") == key["segment"]),
        "problem_statement": float(
            isinstance(statement, Mapping) and _matches_problem_statement(case, statement)
        ),
    }


def reference_answer(case):
    """Build a complete fixture answer from the planted key."""
    key = case["answer_key"]
    return {
        "tags": dict(key["tags"]),
        "segment": key["segment"],
        "problem_statement": {
            "user": key["segment"],
            "need": key["need"],
            "note_ids": list(key["support_note_ids"]),
        },
    }


def main():
    cases = load_cases()
    if not cases:
        raise SystemExit("No framing cases found")
    for name, solver in (("reference", reference_answer), ("blank", lambda _: {})):
        scores = [score(case, solver(case)) for case in cases]
        summary = ", ".join(
            f"{step}={sum(row[step] for row in scores) / len(scores):.0%}"
            for step in scores[0]
        )
        print(f"{name} ({len(cases)} cases): {summary}")


if __name__ == "__main__":
    main()
