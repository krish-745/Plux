import math
from experiments.t020 import e3_guess as E
from experiments.t020 import models as M


def obs(item_id, correct, b=0.0):
    return M.Obs(item_id, b, correct, False, True, "check", 1.0)


def test_g0_matches_plain_elo():
    a, b = E.EloG(None, "c"), M.EloModel(None, "c", threshold=0.85)
    for ok in (True, False, True, True):
        a.observe(obs("syn:c:00", ok)); b.observe(obs("syn:c:00", ok))
    assert math.isclose(a.theta, b.theta)


def test_told_formats_and_floor():
    g = E.EloG(None, "c", guess=True, told=True)
    assert g._g("syn:c:00") == 0.25 and g._g("syn:c:01") == 0.0
    g.observe(obs("syn:c:00", True))
    assert math.isclose(g.theta, 0.4 * (1 - (0.25 + 0.75 * 0.5)))


def test_fastk_first_step():
    f = E.EloG(None, "c", fastk=True)
    f.observe(obs("syn:c:00", True))
    assert math.isclose(f.theta, 0.4 * 2.5 * 0.5)
