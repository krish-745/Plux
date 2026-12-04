import numpy as np
import pytest

from experiments.prototype_2.config import Config
from experiments.prototype_2.item_params import ItemParams
from experiments.unified_loop.diagnostic_models import Bkt, Grid, Handoff, Laplace, fit_counts

MCQ = ItemParams("mcq", 1.0, 0.4, 0.25, "mcq")
NUMERIC = ItemParams("numeric", 1.0, -0.4, 0.02, "numeric")


@pytest.mark.parametrize("correct", [False, True])
@pytest.mark.parametrize("item", [MCQ, NUMERIC])
def test_grid_normalizes_and_matches_fine_grid(item, correct):
    model = Grid(0.0, 1.0)
    reference = Grid(0.0, 1.0, size=401)
    for _ in range(3):
        model.observe(item, correct)
        reference.observe(item, correct)
    assert model.mass.sum() == pytest.approx(1.0)
    assert model.predict(item) == pytest.approx(reference.predict(item), abs=0.001)
    assert model.moments()[0] > 0 if correct else model.moments()[0] < 0


def test_variance_reduction_matches_both_possible_posteriors():
    model = Grid(0.0, 1.0)
    p = model.predict(MCQ)
    variance = model.moments()[1]
    after = []
    for correct in (True, False):
        shadow = Grid(0.0, 1.0)
        shadow.observe(MCQ, correct)
        after.append(shadow.moments()[1])
    assert model.score(MCQ) == pytest.approx(variance - (p * after[0] + (1 - p) * after[1]))


def test_grid_handoff_preserves_moments_and_no_credit_for_zero_weight():
    cfg = Config()
    grid = Grid(0.0, 1.0, cfg.process_noise)
    irt = Laplace(0.0, 1.0, cfg)
    model = Handoff(grid, irt, 2, project_grid=True)
    before = grid.mass.copy()
    model.observe(MCQ, True, 0.0)
    assert np.array_equal(before, grid.mass)
    model.observe(MCQ, True)
    assert model.active is grid
    model.observe(MCQ, False)
    assert model.active is irt
    assert (irt.theta, irt.variance) == grid.moments()


def test_alternative_handoff_uses_the_same_irt_observations_exactly_once():
    cfg = Config()
    irt = Laplace(0.0, 1.0, cfg)
    baseline = Laplace(0.0, 1.0, cfg)
    model = Handoff(Bkt(), irt, 4)
    for correct in (True, False, False, True, True):
        model.observe(MCQ, correct)
        baseline.observe(MCQ, correct)
    assert model.active is irt
    assert model.predict(NUMERIC) == baseline.predict(NUMERIC)


@pytest.mark.parametrize("recent", [False, True])
def test_count_fit_can_learn_reversed_item_prior(recent):
    histories = [[(NUMERIC, False), (MCQ, True)] for _ in range(10)]
    coef = fit_counts(histories, recent)
    assert len(coef) == (6 if recent else 5)
    assert np.isfinite(coef).all()
