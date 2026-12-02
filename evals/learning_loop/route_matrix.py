"""Compact in-process coverage matrix for every selectable programme and goal route."""
from __future__ import annotations

import argparse
import json
import os
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from evals.metamorphic import run as meta


def build_route_matrix(world) -> dict:
    """Report actual onboarding choices, visible courses, targets, subjects, and materials."""
    from prototype.api import onboarding, programmes, retrieve

    options = onboarding.options()
    programme_names = [row["name"] for row in options["programmes"]]
    goals = [row["id"] for row in options["goals"]]
    goal_rows = {row["id"]: row for row in options["goals"]}

    @lru_cache(maxsize=None)
    def target_material(graph: str, skill: str) -> tuple[int, int]:
        result = retrieve.skill_materials(graph, skill, notes=3, resources=3)
        return len(result["notes"]), len(result["resources"])

    programme_rows = []
    pairs = []
    for programme in programme_names:
        scope = programmes.scope(world.kg, programme)
        view = programmes.view(world.kg, programme)
        programme_graphs = retrieve.graphs_for({"programme": programme, "goal_id": None})
        course_topics = set().union(*(set(course.teaches) for course in view.courses.values())) if view.courses else set()
        programme_rows.append({
            "name": programme,
            "scope": scope,
            "visible_courses": len(view.courses),
            "academic_graphs": programme_graphs,
        })
        for goal_id in goals:
            goal = world.kg.goals[goal_id]
            goal_targets = set(goal.targets)
            outside_targets = world.kg.ext_goal_targets.get(goal_id, {})
            outside_ids = sorted(outside_targets)
            target_ids = outside_ids if outside_ids else sorted(goal_targets)
            goal_graphs = retrieve.graphs_for({"programme": programme, "goal_id": goal_id})
            material_graphs = [g for g in goal_graphs if g in {"founder", "design"}] or programme_graphs

            shown = onboarding.options(programme=programme, goal_id=goal_id)["subjects"]
            all_subjects = onboarding.subjects(world, goal_id, programme)
            checkable = [row["code"] for row in all_subjects if row["checkable"]]
            material_targets = 0
            note_rows = 0
            resource_rows = 0
            for target in target_ids:
                notes = resources = 0
                for graph in material_graphs:
                    n, r = target_material(graph, target)
                    notes += n
                    resources += r
                if notes or resources:
                    material_targets += 1
                    note_rows += notes
                    resource_rows += resources

            goal_row = goal_rows[goal_id]
            pairs.append({
                "programme": programme,
                "scope": scope,
                "goal_id": goal_id,
                "plan_mode": goal_row["plan_mode"],
                "mapped": goal_row["mapped"],
                "visible_courses": len(view.courses),
                "goal_target_count": len(goal_targets),
                "goal_targets_taught_by_visible_courses": len(goal_targets & course_topics),
                "outside_target_count": len(outside_ids),
                "subjects_shown": len(shown),
                "subjects_total": len(all_subjects),
                "subjects_with_questions": sum(row["questions"] > 0 for row in all_subjects),
                "checkable_subject_count": len(checkable),
                "no_checkable_subject_count": len(all_subjects) - len(checkable),
                "checkable_subject_codes": checkable,
                "target_material_count": material_targets,
                "target_material_considered": len(target_ids),
                "target_note_rows": note_rows,
                "target_resource_rows": resource_rows,
                "unsupported_zero_target": not goal_targets and not outside_ids and not goal_row["mapped"],
            })

    return {
        "method": "in-process onboarding options and subjects over the actual runtime graph; cached retrieve.skill_materials lookups",
        "counts": {
            "programmes": len(programme_names),
            "goals": len(goals),
            "pairs": len(pairs),
            "zero_subject_pairs": sum(row["subjects_shown"] == 0 for row in pairs),
            "zero_checkable_pairs": sum(row["checkable_subject_count"] == 0 for row in pairs),
            "zero_target_material_pairs": sum(row["target_material_count"] == 0 for row in pairs),
            "unsupported_zero_target_goals": sorted({
                row["goal_id"] for row in pairs if row["unsupported_zero_target"]
            }),
        },
        "programmes": programme_rows,
        "goals": [{
            "id": goal_id,
            "plan_mode": goal_rows[goal_id]["plan_mode"],
            "mapped": goal_rows[goal_id]["mapped"],
            "goal_target_count": len(world.kg.goals[goal_id].targets),
            "outside_target_count": len(world.kg.ext_goal_targets.get(goal_id, {})),
            "mock": goal_rows[goal_id]["mock"],
            "guidance_resources": goal_rows[goal_id]["resources"],
        } for goal_id in goals],
        "pairs": pairs,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Write the JSON matrix here")
    args = parser.parse_args()
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        parser.error("set P1_TEST_DB to a dedicated database whose name starts with funda_test_")
    if not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set P1_TEST_DB_ADMIN to the disposable PostgreSQL admin DSN")
    with TemporaryDirectory(prefix="funda-route-matrix-state-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        report = build_route_matrix(meta.build_world())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
