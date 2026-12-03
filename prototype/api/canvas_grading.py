"""Adapt DATA's Canvas export checker to the release-backed mock runner."""

import hashlib
import json
import os
import re
from fractions import Fraction
from functools import lru_cache
from pathlib import Path


MODALITY = "canvas_range_check"
ASSETS = Path(__file__).resolve().parents[2] / "bank/scripts/design_ranges"
# JSONB rejects a NUL escape but accepts an escaped backslash followed by "u0000".
NUL_ESCAPE = re.compile(r"(?<!\\)(?:\\\\)*\\u0000")


class CanvasPolicyError(ValueError):
    """A blueprint cannot be resolved against DATA's task registry."""


def enabled():
    return os.environ.get("FUNDA_CANVAS_GRADING") == "1"


@lru_cache(maxsize=1)
def _tasks():
    tasks = json.loads((ASSETS / "tasks.json").read_text(encoding="utf-8"))
    return {task["id"]: task for task in tasks}


def _task(task_id):
    task = _tasks().get(task_id)
    if task is None:
        raise CanvasPolicyError(f"Unknown Canvas task: {task_id}")
    return task


def grade_task(task_id, document):
    from bank.scripts.design_ranges.check import evaluate

    task = _task(task_id)
    return evaluate(document, required=task["checks"], reusable=task.get("reusable", False),
                    require_body=task.get("require_body", False))


def storable_document(document):
    """Treat unsupported JSONB values as an empty submission."""
    try:
        encoded = json.dumps(document, ensure_ascii=False, allow_nan=False)
        encoded.encode("utf-8")
    except (ValueError, RecursionError):
        return None
    return None if NUL_ESCAPE.search(encoded) else document


def practical_section(goal, declarations, existing_ids):
    if not isinstance(declarations, list):
        raise CanvasPolicyError("canvas_range_checks must be a list of tasks")
    items, used = [], set(existing_ids)
    for slot, spec in enumerate(declarations, start=1):
        if (not isinstance(spec, dict) or spec.keys() != {"id", "marks"}
                or not isinstance(spec["id"], str) or type(spec["marks"]) is not int or spec["marks"] <= 0):
            raise CanvasPolicyError("Each Canvas task needs an ID and positive integer marks")
        task_id = spec["id"]
        task = _task(task_id)
        if task_id in used or goal not in task["goal_ids"]:
            raise CanvasPolicyError(f"Canvas task is duplicated or assigned to the wrong goal: {task_id}")
        used.add(task_id)
        items.append({**spec, "slot": slot, "format": MODALITY,
                      **{key: task[key] for key in ("title", "brief", "goal_ids", "skill_ids")}})
    return {
        "name": "Canvas range checks", "modality": MODALITY, "time_limit_s": None,
        "expected_items": len(items), "max_marks": sum(item["marks"] for item in items), "items": items,
    }


def add_practical_result(result, section, responses):
    tasks = {}
    points = Fraction()
    for item in section["items"]:
        task_id = item["id"]
        receipt = grade_task(task_id, responses.get(task_id))
        earned = Fraction(receipt["score"] * item["marks"], 100)
        tasks[task_id] = {**receipt, "marks": str(earned), "max_marks": item["marks"],
                          "skill_ids": item["skill_ids"]}
        if receipt["passed"]:
            tasks[task_id]["evidence_kind"] = "code_checked_hygiene"
        result["results"][task_id] = receipt["passed"]
        points += earned
    return {**result, "marks": str(Fraction(result["marks"]) + points),
            "practical": {"name": section["name"], "marks": str(points),
                          "max_marks": section["max_marks"], "tasks": tasks}}


@lru_cache(maxsize=1)
def policy_digests():
    paths = [Path(__file__), *(ASSETS / name for name in ("check.py", "schema.json", "tasks.json"))]
    return [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
