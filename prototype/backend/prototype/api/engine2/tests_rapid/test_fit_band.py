"""R-022: the fit band is computed by code from the goal's skill weights and the student's own courses."""

from types import SimpleNamespace as NS

from prototype.api.engine2 import fit_band as F

TARGETS = {"a": 1.0, "b": 1.0, "c": 0.8, "d": 0.4}


def _courses(*teaches):
    return {f"C{i}": NS(code=f"C{i}", teaches=t) for i, t in enumerate(teaches)}


def test_band_is_the_weight_share_the_courses_teach():
    own = _courses({"a": 0.9, "b": 0.9}, {"c": 0.2})  # c is only touched on (depth under 0.5): not covered
    r = F.compute(own, TARGETS, {}, lambda m: 20)
    assert r["band"] == round(2.0 / 3.2, 3)
    assert r["covered_n"] == 2 and r["total_n"] == 4


def test_fewer_courses_means_a_lower_band_and_outside_steps_with_hours():
    cse = _courses({"a": 0.9, "b": 0.9, "c": 0.9, "d": 0.9})
    mech = _courses({"d": 0.9})
    hi, lo = F.compute(cse, TARGETS, {}, lambda m: 30), F.compute(mech, TARGETS, {}, lambda m: 30)
    assert hi["band"] == 1.0 and hi["outside_steps"] == [] and hi["extra_hours"] == 0
    assert lo["band"] < hi["band"]
    assert [s["skill"] for s in lo["outside_steps"]] == ["a", "b", "c"]  # heaviest first; d (0.4) is not a step
    assert lo["extra_hours"] == 1.5  # three steps of 30 minutes


def test_the_goals_outside_material_is_never_covered_by_a_course():
    r = F.compute(_courses({"a": 0.9}), {"a": 1.0}, {"x": 1.0}, lambda m: 60)
    assert r["band"] == 0.5 and [s["skill"] for s in r["outside_steps"]] == ["x"]


def test_same_inputs_same_output_and_words_state_the_percent():
    own = _courses({"a": 0.9})
    r1, r2 = F.compute(own, TARGETS, {}, lambda m: 20), F.compute(own, TARGETS, {}, lambda m: 20)
    assert r1 == r2
    assert f"{round(r1['band'] * 100)}%" in F.words(r1, "Software Engineer")
    assert "cover" in F.words(r1, "Software Engineer")


def test_a_goal_with_no_skills_has_no_band_not_a_made_up_one():
    assert F.compute(_courses({"a": 0.9}), {}, {}, lambda m: 20)["band"] is None
