"""T165: ordered goals, a goal's neighbourhood, the next horizon. Pure functions, no database."""

from experiments.prototype_1_3 import goals_view as gv
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import SkillKTState, StudentProfile


def kg_and_students():
    seed, students = mock_seed()
    return KnowledgeGraph(seed), {s["student_id"]: StudentProfile(**s) for s in students}


def states_for(goal, proven):
    return {
        m: SkillKTState(skill_id=m, alpha=1, beta=1, p_mastery=0.5, proficiency_demonstrated=proven)
        for m in goal.targets
    }


def test_old_profile_gives_one_item_list():
    _, ps = kg_and_students()
    assert ps["riya"].goal_ids == []
    assert gv.goal_order(ps["riya"]) == ["GOAL_SWE"]


def test_order_primary_first_dedup_deterministic():
    _, ps = kg_and_students()
    p = ps["riya"].model_copy(update={"goal_ids": ["GOAL_UPSC", "GOAL_SWE", "GOAL_UPSC", "GOAL_DATA_ANALYTICS"]})
    assert gv.goal_order(p) == ["GOAL_SWE", "GOAL_UPSC", "GOAL_DATA_ANALYTICS"]
    assert gv.goal_order(p) == gv.goal_order(p)


def test_neighbourhood_ranked_with_shared_items():
    kg, _ = kg_and_students()
    n = gv.neighbourhood(kg, "GOAL_SWE")
    assert n == gv.neighbourhood(kg, "GOAL_SWE")
    ids = [x["goal_id"] for x in n]
    assert ids and "GOAL_SWE" not in ids
    scores = [x["score"] for x in n]
    assert scores == sorted(scores, reverse=True)
    top = n[0]
    assert top["goal_id"] == "GOAL_DATA_ANALYTICS"
    assert top["shared_topics"] and top["counts_for"] == 2
    assert top["score"] == len(top["shared_topics"]) + len(top["shared_courses"])


def test_next_horizon_null_while_goal_open():
    kg, ps = kg_and_students()
    st = states_for(kg.goals["GOAL_SWE"], False)
    assert gv.next_horizon(kg, ps["riya"], st) is None


def test_next_horizon_offers_next_goal_when_covered():
    kg, ps = kg_and_students()
    p = ps["riya"].model_copy(update={"goal_ids": ["GOAL_SWE", "GOAL_UPSC"]})
    st = states_for(kg.goals["GOAL_SWE"], True)
    h = gv.next_horizon(kg, p, st)
    assert h["goal_id"] == "GOAL_UPSC" and h["reason"] == "goal_covered" and h["source"] == "ordered"
    assert h == gv.next_horizon(kg, p, st)


def test_next_horizon_top_neighbour_when_no_next_goal():
    kg, ps = kg_and_students()
    st = states_for(kg.goals["GOAL_SWE"], True)
    h = gv.next_horizon(kg, ps["riya"], st)
    assert h["goal_id"] == gv.neighbourhood(kg, "GOAL_SWE")[0]["goal_id"] and h["source"] == "neighbour"


def test_next_horizon_at_last_semester():
    kg, ps = kg_and_students()
    p = ps["riya"].model_copy(update={"current_semester": 8})
    st = states_for(kg.goals["GOAL_SWE"], False)
    assert gv.next_horizon(kg, p, st)["reason"] == "last_semester"
