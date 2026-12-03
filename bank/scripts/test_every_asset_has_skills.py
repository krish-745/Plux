"""Require explicit KG skill coverage or an honest unmapped reason for script assets."""

import json
from pathlib import Path

from bank.scripts.design_ranges.check import RULES, evaluate

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "bank/scripts"
TASK_DIR = SCRIPTS / "design_ranges"
DESIGN_GRAPH = ROOT / "kg/design"
TASK_FILES = tuple(TASK_DIR.glob("tasks.json"))
FRAMING_FILES = tuple(SCRIPTS.glob("framing_cases/cases_*.json"))
FIRST_VERSION_FILES = tuple(SCRIPTS.glob("flows/first_version_briefs.json"))
ASSET_FILES = sorted(path for path in SCRIPTS.glob("*/*.json") if path.name != "schema.json")


def topic_ids(topics):
    for node in topics:
        if "id" in node:
            yield node["id"]
        yield from topic_ids(node.get("children", []))


def kg_skill_ids():
    seeded = {
        skill["id"]
        for path in (ROOT / "seed_data/kg").glob("*/kg_skills.json")
        for skill in json.loads(path.read_text(encoding="utf-8-sig"))
    }
    authored = set()
    for path in (ROOT / "kg").glob("*/*/courses/*.json"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            authored.update(topic_ids(data.get("topics", [])))
    return seeded & authored


def records(value):
    if isinstance(value, list):
        for child in value:
            yield from records(child)
    elif isinstance(value, dict):
        if "id" in value:
            yield value
        else:
            for child in value.values():
                yield from records(child)


def test_every_asset_has_skills_or_an_explicit_reason():
    available = kg_skill_ids()
    assert ASSET_FILES, "no bank/scripts asset data files found"
    missing = []
    invalid = []
    for path in ASSET_FILES:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
        rows = list(records(document))
        assert rows, f"no asset records found in {path.relative_to(ROOT)}"
        for row in rows:
            skill_ids = row.get("skill_ids")
            reason = row.get("skill_unmapped_reason")
            label = f"{path.relative_to(ROOT)}:{row['id']}"
            if not skill_ids and not reason:
                missing.append(label)
            if skill_ids and (
                not isinstance(skill_ids, list)
                or len(skill_ids) != len(set(skill_ids))
                or not set(skill_ids) <= available
            ):
                invalid.append(label)
    assert not missing, f"assets need skill_ids or skill_unmapped_reason: {missing}"
    assert not invalid, f"assets contain unknown or duplicate KG skill ids: {invalid}"


def test_studio_skill_map_matches_asset_annotations():
    skill_map = json.loads((ROOT / "bank/scripts/skill_map.json").read_text())
    rules = skill_map["rules"]
    assert skill_map["source"] == "docs/prd_v2/03g-studio-and-deep-goals.md"
    assert rules["planted_screens"]["prd_modalities"] == ["M12", "M13"]
    screen_map = rules["planted_screens"]["planting_field_skill_ids"]
    for path in sorted((ROOT / "bank/scripts/planted_screens").glob("screens_*.json")):
        for row in json.loads(path.read_text()):
            expected = sorted({skill for field in row["planting"] for skill in screen_map[field]})
            assert row["skill_ids"] == expected, row["id"]
    assert rules["ax"]["prd_modalities"] == ["M15"]
    for path in sorted((ROOT / "bank/scripts/ax").glob("scenarios_*.json")):
        for row in json.loads(path.read_text()):
            assert row["skill_ids"] == rules["ax"]["skill_ids"], row["id"]
    case_skills = rules["founder_cases"]["case_skill_ids"]
    case_unmapped = rules["founder_cases"]["unmapped"]
    assert rules["founder_cases"]["prd_modalities"] == ["M18"]
    for path in sorted((ROOT / "bank/scripts/founder_cases").glob("cases_*.json")):
        for row in json.loads(path.read_text()):
            if row["id"] in case_skills:
                assert row["skill_ids"] == case_skills[row["id"]]
            else:
                assert row["skill_unmapped_reason"] == case_unmapped[row["id"]]


def test_t179_skill_map_matches_asset_annotations():
    scripts = ROOT / "bank/scripts"
    rules = json.loads((scripts / "skill_map.json").read_text())["rules"]
    for group in ("design_framing", "gs_prelims", "mains_writing", "sop_structure"):
        rule = rules[group]
        rows = json.loads((scripts / group / rule["asset_file"]).read_text())
        if "asset_skill_ids" in rule:
            assert {row["id"]: row["skill_ids"] for row in rows} == rule["asset_skill_ids"]
        else:
            assert all(row["skill_ids"] == rule["skill_ids"] for row in rows)

def test_design_range_assets_have_designer_skills():
    authored = {
        skill
        for course in (DESIGN_GRAPH / "ext/courses").glob("*.json")
        for skill in topic_ids(json.loads(course.read_text())["topics"])
    }
    seeded = {skill["id"] for skill in json.loads((ROOT / "seed_data/kg/design/kg_skills.json").read_text())}
    designer = next(goal for goal in json.loads((DESIGN_GRAPH / "goals.json").read_text()) if goal["id"] == "goal_designer")
    available = authored & seeded & {link["skill"] for link in designer["skills"]}
    assert TASK_FILES
    for path in TASK_FILES:
        tasks = json.loads(path.read_text())
        assert len(tasks) == len({task["id"] for task in tasks}) == 8
        for task in tasks:
            skills = task["skill_ids"]
            assert skills and len(set(skills)) == len(skills), task["id"]
            assert set(skills) <= available, (task["id"], set(skills) - available)
            assert task["goal_ids"] == ["goal_designer"]
            assert task["kind"] == "design_tool" and task["modality"] == "M12"
            assert task["checks"] and set(task["checks"]) <= RULES.keys()


def test_new_proof_assets_have_goal_links():
    assert TASK_FILES and FRAMING_FILES and FIRST_VERSION_FILES
    goals = {}
    for graph in ("design", "founder"):
        for goal in json.loads((ROOT / "kg" / graph / "goals.json").read_text()):
            goals[goal["id"]] = {link["skill"] for link in goal["skills"]}
    for path in (*TASK_FILES, *FRAMING_FILES, *FIRST_VERSION_FILES):
        assert path in ASSET_FILES
        for asset in records(json.loads(path.read_text())):
            goal, = asset["goal_ids"]
            assert asset["skill_ids"] and set(asset["skill_ids"]) <= goals[goal], asset["id"]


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
