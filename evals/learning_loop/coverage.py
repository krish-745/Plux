"""Inventory the question pools constructed by the PostgreSQL-backed planner."""
from collections import Counter, defaultdict


def audit_coverage(world, minimum_quiz_pool: int = 3) -> dict:
    """Measure every loaded skill against the same objective proof-key checks as the replay."""
    from prototype.api import db, kg_read
    from prototype.api.engine import PROOF_TRUST

    with db.cursor() as cur:
        cur.execute(
            "SELECT id, source FROM kg_questions WHERE kind = 'question' "
            "AND trust = ANY(%s) AND NOT needs_figure AND bank_version = (SELECT max(version) FROM bank_releases)",
            (sorted(PROOF_TRUST),),
        )
        trusted = {row["id"]: row["source"] for row in cur.fetchall()}
    eligible = {
        qid for qid in trusted if (key := kg_read.key_for(qid)) and key[0].gradable
    }

    skills = world.kg.micro
    dependents = Counter(
        prerequisite
        for skill in skills
        for prerequisite in world.kg.direct_prereqs(skill)
        if prerequisite in skills
    )
    course_programmes = world.kg.seed.get("course_programmes", {})
    programmes = defaultdict(set)
    for code, course in world.kg.courses.items():
        for skill in course.teaches:
            programmes[skill].update(course_programmes.get(code, []))

    goal_needs = defaultdict(dict)
    for goal_id, goal in world.kg.goals.items():
        for target in goal.targets:
            weight = goal.weights.get(target, 1.0)
            for skill in (target, *world.kg.prereqs(target)):
                goal_needs[skill][goal_id] = max(goal_needs[skill].get(goal_id, 0.0), weight)

    rows = []
    for skill in sorted(skills):
        mapped = {
            kg_read.question_id(resource.id)
            for resource in world.kg.resources_for(skill)
            if resource.activity == "quiz_item"
        }
        pool = eligible & mapped
        need = max(goal_needs[skill].values(), default=0.0)
        fan_out = dependents[skill]
        rows.append({
            "skill": skill,
            "programmes": sorted(programmes[skill]),
            "goal_routes": sorted(goal_needs[skill]),
            "dependents": fan_out,
            "mapped_quizzes": len(mapped),
            "eligible_quizzes": len(pool),
            "eligible_generated_quizzes": sum(trusted[qid] == "generated" for qid in pool),
            "suggested_priority": round((1 + fan_out) * (1 + need), 6),
        })

    shortages = sorted(
        (row for row in rows if row["eligible_quizzes"] < minimum_quiz_pool),
        key=lambda row: (-row["suggested_priority"], row["eligible_quizzes"], row["skill"]),
    )
    labels = sorted({programme for row in rows for programme in row["programmes"]})
    return {
        "loaded_programmes": world.kg.seed.get("programmes_loaded", []),
        "minimum_quiz_pool": minimum_quiz_pool,
        "all": _counts(rows, minimum_quiz_pool),
        "prerequisites": _counts([row for row in rows if row["dependents"]], minimum_quiz_pool),
        "per_programme": {
            name: _counts([row for row in rows if name in row["programmes"]], minimum_quiz_pool)
            for name in labels
        },
        "unassigned_to_programme": _counts([row for row in rows if not row["programmes"]], minimum_quiz_pool),
        "generation_candidates": shortages,
    }


def _counts(rows: list[dict], minimum: int) -> dict:
    return {
        "skills": len(rows),
        "zero_mapped": sum(row["mapped_quizzes"] == 0 for row in rows),
        "zero_eligible": sum(row["eligible_quizzes"] == 0 for row in rows),
        "mapped_but_zero_eligible": sum(
            row["mapped_quizzes"] > 0 and row["eligible_quizzes"] == 0 for row in rows
        ),
        "below_minimum": sum(row["eligible_quizzes"] < minimum for row in rows),
        "skill_question_pairs_needed_for_minimum": sum(
            max(0, minimum - row["eligible_quizzes"]) for row in rows
        ),
        "mapped_skill_question_pairs": sum(row["mapped_quizzes"] for row in rows),
        "eligible_skill_question_pairs": sum(row["eligible_quizzes"] for row in rows),
        "eligible_generated_skill_question_pairs": sum(row["eligible_generated_quizzes"] for row in rows),
    }
