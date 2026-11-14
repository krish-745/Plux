from experiments.t020.e4_struggle import Unit, WheelSpin, score_arm


def test_wheel_spin_fires_at_ten_without_three_in_a_row():
    w = WheelSpin()
    seq = [True, True, False] * 4
    fired = [w.observe("u", x) for x in seq]
    assert fired.index(True) == 9 and sum(fired) == 1


def test_wheel_spin_quiet_after_three_in_a_row():
    w = WheelSpin()
    assert not any(w.observe("u", x) for x in [True, True, True] + [False] * 20)


def test_unit_truth_flat_low_is_struggle_rising_is_not():
    u, t = Unit(), {"a": 0.4}
    out = []
    for _ in range(12):
        out.append(u.add("a", t))
    assert out[3] is None and out[-1] is True
    u2, t2 = Unit(), {"a": 0.2}
    out2 = []
    for _ in range(12):
        t2["a"] += 0.03
        out2.append(u2.add("a", t2))
    assert out2[-1] is False


def test_cannot_fire_counts_short_struggling_units():
    rows = [dict(leaf="a", card="a", tl=True, X=False)] * 6
    r = score_arm([rows], "X", "leaf", "tl")
    assert r["cant_fire_units"] == 1 and r["episodes"] == 1 and r["detected"] == 0 and r["lead_mean"] == 6
