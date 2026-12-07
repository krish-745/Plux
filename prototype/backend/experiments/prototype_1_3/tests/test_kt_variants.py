"""The belief-update variants (kt_variants.py): the baseline is untouched, and each approach does what it claims.

Thresholds are the ones the numbers support. A 0.9 followed by five 0.1 cannot push a mean below 0.10: the buckets
average the evidence, and the audit's own table shows 0.37. What the prototype fixes is the *floor* on P(L) and the
*frozen* idle belief, not the mean after mixed evidence.
"""

from __future__ import annotations

import random

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3.schemas import Calibration

CAL = Calibration(item_difficulty={"i1": 0.4, "i2": -0.3})
BASE = V.VARIANTS["V0_baseline"]
W = 1.2


def feed(cfg, scores, gap=1.0):
    s, t = V.init_skill(cfg, "x", CAL), 0.0
    for y in scores:
        t += gap
        s = V.update_skill(cfg, s, y, W, None, t, CAL)
    return s, t


def test_baseline_flags_equal_the_original_engine():
    rng = random.Random(7)
    for _ in range(200):
        a, b, t = kt.init_skill("x", CAL), V.init_skill(BASE, "x", CAL), 0.0
        for _step in range(rng.randint(1, 25)):
            t += rng.choice([0, 0.5, 3, 40, 200])
            y, w, item = rng.random(), rng.choice([1.2, 1.8, 3.3, 5.0]), rng.choice([None, "i1", "i2"])
            a, b = kt.update_skill(a, y, w, item, t, CAL), V.update_skill(BASE, b, y, w, item, t, CAL)
            da, db = a.model_dump(), b.model_dump()
            for k in ("stability_days", "prior_mean"):  # fields the baseline never touches
                da.pop(k), db.pop(k)
            assert da == db


def test_installed_swaps_the_pipeline_and_restores_the_baseline():
    originals = (kt.init_skill, kt.update_skill, kt.combine_grades, kt.project_state_at)
    with V.installed(V.VARIANTS["V6_all"]):
        assert kt.update_skill is not originals[1]
    assert (kt.init_skill, kt.update_skill, kt.combine_grades, kt.project_state_at) == originals


def test_the_prototype_belief_is_not_a_ratchet_but_the_app_rule_is():
    for cfg in V.VARIANTS.values():
        s, _ = feed(cfg, [0.9] + [0.1] * 5)
        assert s.predicted_mean < 0.5
    assert V.appmax_estimate([0.9] + [0.1] * 5) == 0.9  # app/student_state.py keeps the best score forever


@pytest.mark.parametrize("name", ["V3_scaled_transit", "V6_all"])
def test_scaled_transit_lets_p_mastery_fall_below_the_015_floor(name):
    base, _ = feed(BASE, [0.0] * 10)
    s, _ = feed(V.VARIANTS[name], [0.0] * 10)
    assert base.p_mastery == pytest.approx(0.15, abs=1e-3)
    assert s.p_mastery < 0.05


def test_scaled_transit_still_lets_a_strong_result_raise_p_mastery():
    s, _ = feed(V.VARIANTS["V3_scaled_transit"], [0.95] * 4)
    assert s.p_mastery > 0.9


@pytest.mark.parametrize("name", ["V5_symmetric", "V6_all"])
def test_symmetric_update_has_no_upward_drift(name):
    cfg = V.VARIANTS[name]
    s0 = V.init_skill(cfg, "x", CAL)
    s1 = V.update_skill(cfg, s0, 0.0, W, None, 0.0, CAL)  # no gap, a miss
    assert s1.alpha == pytest.approx(s0.alpha + W * kt.clip(0.0))  # exactly w * y_adj, nothing else
    lo, _ = feed(cfg, [0.0] * 10)
    assert lo.predicted_mean < feed(BASE, [0.0] * 10)[0].predicted_mean


def test_retrievability_decays_smoothly_with_no_plateau():
    r = [V.retrievability(d, 30.0) for d in (0, 1, 30, 53, 100, 400, 1500)]
    assert r[0] == 1.0
    assert all(a > b for a, b in zip(r, r[1:], strict=False))
    assert V.retrievability(53, 30.0) > V.retrievability(1500, 30.0) + 0.3  # the baseline cap made these equal


@pytest.mark.parametrize("name", ["V1_powerlaw", "V6_all"])
def test_an_event_after_a_longer_gap_gives_a_strictly_lower_belief(name):
    cfg = V.VARIANTS[name]
    base, t = feed(cfg, [1.0] * 5)
    after = [V.update_skill(cfg, base, 0.7, W, None, t + d, CAL) for d in (53, 400, 1500)]
    for field in ("predicted_mean", "lcb_25", "p_mastery"):
        vals = [getattr(s, field) for s in after]
        assert vals[0] > vals[1] > vals[2], field
    # the baseline gives identical buckets for all three gaps: the finding
    b, tb = feed(BASE, [1.0] * 5)
    same = [V.update_skill(BASE, b, 0.7, W, None, tb + d, CAL) for d in (53, 400, 1500)]
    assert len({round(s.predicted_mean, 9) for s in same}) == 1


@pytest.mark.parametrize("name", ["V2_powerlaw_project", "V6_all"])
def test_projection_lowers_an_idle_students_belief_without_an_event(name):
    cfg = V.VARIANTS[name]
    base, t = feed(cfg, [1.0] * 5)
    proj = [V.project_state_at(cfg, base, t + d, CAL) for d in (53, 400, 1500)]
    for field in ("predicted_mean", "lcb_25", "p_mastery"):
        vals = [getattr(s, field) for s in proj]
        assert vals[0] > vals[1] > vals[2], field
    assert base.predicted_mean == pytest.approx(
        feed(cfg, [1.0] * 5)[0].predicted_mean
    )  # the stored state is not touched


@pytest.mark.parametrize("name", ["V0_baseline", "V1_powerlaw", "V3_scaled_transit"])
def test_variants_without_projection_leave_idle_belief_frozen(name):
    cfg = V.VARIANTS[name]
    base, t = feed(cfg, [1.0] * 5)
    assert V.project_state_at(cfg, base, t + 1500, CAL) is base


def test_projection_can_take_a_proficient_skill_back_under_the_gate():
    cfg = V.VARIANTS["V2_powerlaw_project"]
    base, t = feed(cfg, [0.8] * 4)
    assert base.proficiency_demonstrated
    assert not V.project_state_at(cfg, base, t + 1500, CAL).proficiency_demonstrated


def test_weighted_prior_is_not_masked_by_one_strong_course():
    pairs = [(0.9, 0.5), (0.45, 1.0)]
    assert V.combine_grades(BASE, pairs) == 0.9
    assert V.combine_grades(V.VARIANTS["V4_weighted_prior"], pairs) == pytest.approx(0.6)
    equal = [(0.9, 1.0), (0.5, 1.0)]
    assert V.combine_grades(V.VARIANTS["V4_weighted_prior"], equal) == pytest.approx(0.7)  # plain mean at equal weights


def test_store_priors_use_the_installed_prior_rule():
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed

    seed, students = mock_seed()
    seed["courses"].append(
        dict(
            code="CS150",
            title="Second programming course",
            credits=3,
            semester_offered="Both",
            course_type="Core",
            teaches={"micro_arrays": 1.0},
        )
    )
    students = [dict(students[0], completed_courses={"CS101": 0.9, "CS150": 0.3})]
    kg = KnowledgeGraph(seed)

    def prior_mean():
        st = Store(kg, CAL)
        st.reset_all(students)
        return st.states("riya")["micro_arrays"].predicted_mean

    base = prior_mean()
    with V.installed(V.VARIANTS["V4_weighted_prior"]):
        weighted = prior_mean()
    assert weighted < base  # the weak grade in the second course now counts
    assert prior_mean() == pytest.approx(base)  # and the baseline is back afterwards


def test_floor_decay_lowers_the_mean_toward_the_floor_and_never_below_it():
    cfg = V.VARIANTS["V7_floor_decay"]
    base, t = feed(cfg, [1.0] * 6)
    m0 = base.predicted_mean
    assert m0 > 0.7
    means = [V.project_state_at(cfg, base, t + d, CAL).predicted_mean for d in (0, 60, 200, 5000)]
    assert means[0] == pytest.approx(m0) and means[0] > means[1] > means[2] > means[3]
    assert means[3] >= cfg.floor - 1e-9
    # one half-life halves the distance to the floor
    assert means[1] == pytest.approx(cfg.floor + (m0 - cfg.floor) * 0.5, abs=0.02)
    # the baseline cannot do this: idle time leaves the mean alone
    assert V.project_state_at(BASE, base, t + 200, CAL).predicted_mean == pytest.approx(m0)


def test_floor_decay_projection_is_pure_and_an_event_after_a_gap_starts_lower():
    cfg = V.VARIANTS["V7_floor_decay"]
    base, t = feed(cfg, [1.0] * 6)
    before = base.model_dump()
    V.project_state_at(cfg, base, t + 90, CAL)
    assert base.model_dump() == before
    after = [V.update_skill(cfg, base, 0.7, W, None, t + d, CAL).predicted_mean for d in (1, 60, 400)]
    assert after[0] > after[1] > after[2]


def test_floor_decay_does_not_touch_a_skill_that_is_below_the_floor():
    cfg = V.VARIANTS["V7_floor_decay"]
    low, t = feed(cfg, [0.0] * 6)
    assert low.predicted_mean < cfg.floor
    assert V.project_state_at(cfg, low, t + 120, CAL).predicted_mean == pytest.approx(low.predicted_mean, abs=0.03)
