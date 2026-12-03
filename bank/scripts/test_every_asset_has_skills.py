"""Check skill and goal links for the design_tool task assets."""

import json
from pathlib import Path

from bank.scripts.design_ranges.check import RULES, evaluate

ROOT = Path(__file__).resolve().parents[2]
TASK_DIR = ROOT / "bank/scripts/design_ranges"
DESIGN_GRAPH = ROOT / "kg/design"
ASSET_FILES = tuple(TASK_DIR.glob("tasks.json"))


def topic_ids(topics):
    for topic in topics:
        yield topic["id"]
        yield from topic_ids(topic.get("children", []))


def test_every_asset_has_skills():
    authored = {
        skill
        for course in (DESIGN_GRAPH / "ext/courses").glob("*.json")
        for skill in topic_ids(json.loads(course.read_text())["topics"])
    }
    seeded = {skill["id"] for skill in json.loads((ROOT / "seed_data/kg/design/kg_skills.json").read_text())}
    designer = next(goal for goal in json.loads((DESIGN_GRAPH / "goals.json").read_text()) if goal["id"] == "goal_designer")
    available = authored & seeded & {link["skill"] for link in designer["skills"]}
    assert ASSET_FILES
    for path in ASSET_FILES:
        tasks = json.loads(path.read_text())
        assert len(tasks) == len({task["id"] for task in tasks}) == 8
        for task in tasks:
            skills = task["skill_ids"]
            assert skills and len(set(skills)) == len(skills), task["id"]
            assert set(skills) <= available, (task["id"], set(skills) - available)
            assert task["goal_ids"] == ["goal_designer"]
            assert task["kind"] == "design_tool" and task["modality"] == "M12"
            assert task["checks"] and set(task["checks"]) <= RULES.keys()


def test_each_task_has_a_passing_reference():
    tasks = json.loads((TASK_DIR / "tasks.json").read_text())
    for task in tasks:
        reusable = task.get("reusable", False)
        reference = "component" if reusable else "card"
        design = json.loads((TASK_DIR / "fixtures" / f"{reference}.json").read_text())
        assert evaluate(
            design, required=task["checks"], reusable=reusable,
            require_body=task.get("require_body", False),
        )["passed"], task["id"]
