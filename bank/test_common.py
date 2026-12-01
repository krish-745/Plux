from bank.common import check_item, check_spread

BASE = {"id": "g_t_0001", "family": "t", "format": "numeric", "question_text": "Two dice: P(sum is 7)?", "answer": "1/6",
        "answer_value": 1 / 6, "tolerance": 0.005, "solution": "6 of 36 outcomes.", "checked_by": "fractions+enumeration",
        "tests": [{"skill": "x_kelly_sizing", "w": 1.0}],
        "difficulty_parts": {"concepts": 1, "length": 1, "insight": 1, "calculation": 1}, "difficulty_raw": 4}


def test_a_good_numeric_item_passes():
    assert check_item(BASE) == []


def test_a_good_mcq_item_passes():
    it = dict(BASE, format="mcq", options=["1/6", "1/36", "7/36", "1/2"], answer="A",
              distractor_reasons=["", "one ordered pair only", "counts sums up to 7", "confuses odd and even"])
    del it["answer_value"], it["tolerance"]
    assert check_item(it) == []


def test_signals_must_be_wrong_options_and_direct_prerequisites():
    it = dict(BASE, format="mcq", options=["a", "b", "c", "d"], answer="A",
              distractor_reasons=["", "wrong", "wrong", "wrong"],
              tests=[{"skill": "cache_mapping", "w": 1}], signals=[None, "cache_basics", None, None])
    assert check_item(it) == []
    for signals in ([None, "no_such_skill", None, None], ["cache_basics", None, None, None],
                    [None, "cache_mapping", None, None], [None], [None, [], None, None]):
        assert any("signals" in error for error in check_item(dict(it, signals=signals)))
    assert any("signals" in error for error in check_item(dict(BASE, signals=[None] * 4)))


def test_bad_items_are_caught():
    assert check_item(dict(BASE, answer_value=0.5))  # answer_value disagrees
    assert check_item(dict(BASE, tests=[{"skill": "no_such_skill", "w": 1}]))
    assert check_item(dict(BASE, difficulty_raw=5))
    assert check_item(dict(BASE, format="mcq", options=["a", "a", "b", "c"], answer="A"))


def test_skills_come_from_the_family_graph():
    founder = dict(BASE, id="g_numbers_cases_0001", family="numbers_cases", tests=[{"skill": "fnd_burn_rate_and_runway", "w": 1}])
    assert check_item(founder) == []
    assert check_item(dict(BASE, tests=[{"skill": "fnd_burn_rate_and_runway", "w": 1}]))  # a founder skill in a cs family
    me = dict(BASE, id="g_me_numeric_0001", family="me_numeric", tests=[{"skill": "rankine_cycle_efficiency", "w": 1}])
    assert check_item(me) == []
    assert check_item(dict(me, tests=[{"skill": "matrix_operations", "w": 1}])) == []  # common skills count for me too
    assert check_item(dict(me, tests=[{"skill": "nash_equilibrium", "w": 1}]))  # an econ skill in an me family


def test_spread_needs_two_per_band():
    assert check_spread([BASE])  # one easy item, no medium or hard
