"""Adobe case 7 on a Mechanical student (N01 shape): the IDE-II pick follows goal weight, not course-code order.

Before the goal `needs` edges to Computer Graphics (CSX24) skills, every IDE-II option scored zero for both engineering
goals and CP-SAT kept CBX02 (Sustainable Engineering) by code order whatever the goal.
"""

from datetime import timedelta

from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes

AI, SWE = "goal_ai_engineer", "goal_software_engineer"
IDE_II_TERM = 5


def _ide_ii(conn) -> set[str]:
    return {r[0] for r in conn.execute(
        "SELECT course_id FROM kg_programme_slots WHERE programme = 'me' AND slot = 'IDE-II'")}


def test_case7_goal_change_ranks_ide_ii_by_goal_weight(pg):
    at = T0.replace(month=7, day=10)
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(onboarding, pg, "n01", at, programme="me", semester=3,
                                      goals=[(AI, True)], hours_per_week=8, session_minutes=25)
    plans = [onboarding.semester_plan("n01", at)]
    for step, goal in enumerate((SWE, AI), start=1):
        later = at + timedelta(minutes=step)
        other = AI if goal == SWE else SWE
        onboarding.save_facts("n01", later, goals=[(other, False), (goal, True)])
        plans.append(onboarding.semester_plan("n01", later))

    ide_ii = _ide_ii(pg)
    for plan in plans:
        picked = set(plan["semesters"][IDE_II_TERM]) & ide_ii
        assert picked == {"CSX24"}, picked  # Computer Graphics, not CBX02 by code order
    # Compulsory courses and the rest of the term stay put; only elective picks may move with the goal.
    for plan in plans[1:]:
        for term, codes in plans[0]["semesters"].items():
            assert {c for c in codes if c.startswith("ME")} == {c for c in plan["semesters"][term] if c.startswith("ME")}
        assert plan["load"] == plans[0]["load"]
    assert plans[2]["semesters"] == plans[0]["semesters"]  # the round trip restores the AI plan
