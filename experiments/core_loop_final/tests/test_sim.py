"""Smoke test for the simulator: a small run returns the metric keys and every certification is a confirm answer."""

import pytest

REQUIRED = {
    "false_proof", "masters_caught", "questions_to_proof", "skills_proven_per_learner", "practice", "confirms",
    "reviews", "gate", "calibration", "certifications",
}


def test_sim_smoke():
    try:
        from experiments.core_loop.kg import load_kg

        load_kg(refresh=False, n_learners=6, seed=20261205)
    except Exception as exc:  # the KG bank cannot be loaded here
        pytest.skip(f"experiments.core_loop.kg cannot load: {exc!r}")

    from experiments.core_loop_final import sim
    if sim.lm is None:  # the benchmark learner model is not vendored into this folder
        pytest.skip("the simulator's benchmark learner model is not available here")
    run = sim.run

    out = run(n_learners=6, days=3)
    missing = REQUIRED - set(out)
    assert not missing, f"missing keys: {sorted(missing)}"
    for cert in out["certifications"]:
        assert cert["mode"] == "confirm", cert
        assert "practice" in cert["prior_modes"], cert
