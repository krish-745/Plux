"""Published course-level permissions for Prototype 2's existing IDE options."""

import json
from pathlib import Path


_RELEASE = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))
_PROGRAMME_NAMES = {
    "aids": "Artificial Intelligence and Data Science",
    "cse": "Computer Science and Engineering",
    "econ": "BS Economics",
    "me": "Mechanical Engineering",
}


def published_permission(programme: str, course_id: str, course_code: str | None) -> tuple[str, bool] | None:
    """Return the published rule ID and whether it allows the student's programme."""
    name = _PROGRAMME_NAMES.get(programme)
    if name is None:
        return None
    rules = _RELEASE["rules"]
    code = course_code if course_code in rules else _RELEASE["matched_aliases"].get(course_id, course_id)
    if code not in rules:
        return None
    rule = rules[code]
    allowed = name not in rule["excluded_programmes"] and (rule["open_to"] == "all" or name in rule["open_to"])
    return f"OE-{code}", allowed
