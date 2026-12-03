"""Goal relevance replay: goal weights change the selected candidate, hard eligibility stays fixed."""

from copy import deepcopy

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import SkillKTState, StudentProfile


def test_swapping_goal_weights_changes_course_choice_without_changing_eligibility():
    seed, _ = mock_seed()
    arrays, vectors = "micro_arrays", "micro_vectors"
    seed["programme"] = "Synthetic Programme"
    seed["courses"] = [
        {
            "code": "C_A",
            "title": "Arrays",
            "credits": 3,
            "semester_offered": "Both",
            "course_type": "Open_Elective",
            "teaches": {arrays: 1.0},
        },
        {
            "code": "C_B",
            "title": "Vectors",
            "credits": 3,
            "semester_offered": "Both",
            "course_type": "Open_Elective",
            "teaches": {vectors: 1.0},
        },
        {
            "code": "C_BLOCKED",
            "title": "Ineligible course",
            "credits": 3,
            "semester_offered": "Both",
            "course_type": "Open_Elective",
            "min_cgpa": 9.5,
            "teaches": {arrays: 1.0, vectors: 1.0},
        },
    ]
    seed["goals"] = [
        {
            "id": "GOAL_X",
            "name": "Synthetic goal",
            "targets": {arrays: 0.7, vectors: 0.7},
            "weights": {arrays: 9.0, vectors: 1.0},
            "milestones": [],
        }
    ]
    kg = KnowledgeGraph(seed)
    profile = StudentProfile(
        student_id="synthetic-pair",
        programme="Synthetic Programme",
        year=2,
        cgpa=8.0,
        goal_id="GOAL_X",
        remaining_open_electives=1,
        next_sem_credit_headroom=20,
        current_semester=1,
        last_semester=1,
    )
    states = {
        node: SkillKTState(skill_id=node, alpha=1, beta=1, p_mastery=0.5)
        for node in kg.micro
    }
    goal = kg.goals["GOAL_X"]
    baseline_profile = profile.model_copy(deep=True)
    baseline_states = deepcopy(states)
    outcomes = []

    for weights in ({arrays: 9.0, vectors: 1.0}, {arrays: 1.0, vectors: 9.0}):
        goal.weights = weights
        candidates, excluded = macro.candidates(profile, goal, kg, states, [])
        result = macro.solve_macro(profile, goal, kg, states)
        chosen = sorted(course for courses in result.semesters.values() for course in courses)
        outcomes.append((candidates, excluded, chosen))

    assert outcomes == [
        (["C_A", "C_B"], {"C_BLOCKED": "CGPA_BELOW_MIN (8.0 < 9.5)"}, ["C_A"]),
        (["C_A", "C_B"], {"C_BLOCKED": "CGPA_BELOW_MIN (8.0 < 9.5)"}, ["C_B"]),
    ]
    assert profile == baseline_profile
    assert states == baseline_states
