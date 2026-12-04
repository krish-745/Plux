from evals.compare import prd_map


def test_every_t090_call_type_is_mapped():
    assert prd_map.unmapped_t090() == []


def test_map_only_names_prd_types():
    assert prd_map.covered() <= set(prd_map.PRD_CALL_TYPES)


def test_grid_is_not_claimed_complete():
    assert prd_map.uncovered() == ["onboarding_parse", "scene_writing", "question_generation",
                                   "open_answer_grading", "red_team", "judge"]
