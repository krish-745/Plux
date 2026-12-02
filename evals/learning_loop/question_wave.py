"""Measure how a multi-programme question wave changes served proof pools."""
from __future__ import annotations

import argparse
import json
import os
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from evals.learning_loop.candidate_bank import staged_generated_questions
from evals.learning_loop.coverage import audit_coverage
from evals.learning_loop.draft_quality import check_drafts
from evals.learning_loop.proof import _inventory
from evals.metamorphic import run as meta


WAVES = ("first", "priority", "scale", "residual")


def generate_wave(seed: int = 0, *, wave: str = "first") -> dict[str, list[dict]]:
    """Generate a studied set of skill pools in graph ownership order."""
    if wave == "residual":
        from evals.learning_loop import scale_residual

        return scale_residual.generate(seed)
    if wave == "scale":
        from evals.learning_loop import (
            scale_discrete,
            scale_math,
            scale_mechanics,
            scale_ml,
            scale_next_ml,
            scale_next_physics,
            scale_next_systems,
            scale_systems,
        )

        groups: dict[str, list[dict]] = {}
        for generator in (
            scale_discrete.generate,
            scale_math.generate,
            scale_mechanics.generate_by_graph,
            scale_ml.generate,
            scale_next_ml.generate,
            scale_next_physics.generate,
            scale_next_systems.generate_by_graph,
            scale_systems.generate_distinct_cases,
        ):
            for graph, rows in generator(seed).items():
                groups.setdefault(graph, []).extend(rows)
        return groups
    if wave == "priority":
        from evals.learning_loop import (
            chainrule_questions,
            glm_questions,
            knn_questions,
            memory_questions,
            paradigms_questions,
            preorder_questions,
            rnnintro_questions,
            stressstrain_questions,
        )

        return {
            "common": [
                *chainrule_questions.generate(seed),
                *preorder_questions.generate(seed),
                *paradigms_questions.generate(seed),
                *stressstrain_questions.generate(seed),
            ],
            "cs": [*knn_questions.generate(seed), *memory_questions.generate(seed), *rnnintro_questions.generate(seed)],
            "econ": glm_questions.generate(seed),
        }
    if wave != "first":
        raise ValueError(f"Unknown wave: {wave}")
    from evals.learning_loop import partials_questions, process_questions, question_families, separable_questions

    return {
        "common": [*partials_questions.generate(seed), *separable_questions.generate(seed)],
        "cs": process_questions.generate(seed),
        "me": question_families.generate(seed, quick_only=True),
    }


def audit_wave(groups: dict[str, list[dict]]) -> dict:
    """Count staged candidates that actually become eligible in the combined planner graph."""
    from prototype.api import db, kg_read

    world = meta.build_world()
    baseline = audit_coverage(world)
    drafts = [item for rows in groups.values() for item in rows]
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT id, question_text FROM kg_questions WHERE kind = 'question' "
            "AND bank_version = (SELECT max(version) FROM bank_releases)"
        )
        quality = check_drafts(drafts, cursor.fetchall())
    targets: dict[str, dict[str, str]] = {}
    for item in drafts:
        form = item["reasoning_form"]
        for tag in item["tests"]:
            targets.setdefault(tag["skill"], {})[item["id"]] = form

    before = {
        skill: sum(not row["rejections"] for row in _inventory(world, skill)[1].values())
        for skill in targets
    }
    rows = {}
    with ExitStack() as stack:
        for graph, items in groups.items():
            stack.enter_context(staged_generated_questions(items, graph=graph))
        staged = meta.build_world()
        counterfactual = audit_coverage(staged)
        for skill, authored in sorted(targets.items()):
            _, inventory = _inventory(staged, skill)
            after = {kg_read.question_id(item) for item, row in inventory.items() if not row["rejections"]}
            admitted = after & authored.keys()
            exercises = {
                kg_read.question_id(resource.id) for resource in staged.kg.resources_for(skill)
                if resource.activity == "active_exercise"
            } & authored.keys()
            rows[skill] = {
                "eligible_before": before[skill],
                "eligible_after": len(after),
                "drafts_eligible": len(admitted),
                "drafts_as_exercise": sorted(exercises - admitted),
                "drafts_missing": sorted(authored.keys() - admitted - exercises),
                "reasoning_forms_eligible": sorted({authored[qid] for qid in admitted}),
            }

    return {
        "draft_questions": len(drafts),
        "draft_quality": quality,
        "global_pools": {"shipped": baseline["all"], "with_draft": counterfactual["all"]},
        "prerequisite_pools": {"shipped": baseline["prerequisites"], "with_draft": counterfactual["prerequisites"]},
        "skills": rows,
        "scope": "Assumed admission in development PostgreSQL; proof pool inventory before personalized scheduling.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wave", choices=WAVES, default="first")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, required=True, help="Write the coverage receipt as JSON")
    args = parser.parse_args()
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_") or not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("Set the disposable PostgreSQL admin DSN and a funda_test_ database name")
    with TemporaryDirectory(prefix="funda-question-wave-") as directory:
        os.environ["P1_DATA_DIR"] = directory
        if not meta._ensure_env_and_db():
            parser.error("Could not connect to the disposable PostgreSQL server")
        report = audit_wave(generate_wave(args.seed, wave=args.wave))
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
