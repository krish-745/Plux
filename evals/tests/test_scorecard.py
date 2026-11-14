from evals import scorecard

CFG = scorecard.load_config()
GATES = {"claims_never_prove": 1.0, "rerun_same": 1.0}


def res(arms, baseline="base", stage="mastery"):
    return {"experiment": "A1", "stage": stage, "baseline": baseline, "harness": "test",
            "arms": {n: {"complexity": c, "metrics": {**GATES, **m}} for n, (c, m) in arms.items()}}


def test_config_weights_sum_to_100_per_stage_and_stages_are_equal():
    for stage, specs in CFG["metrics"].items():
        assert sum(s["weight"] for s in specs.values()) == 100, stage
        assert all(s["better"] in {"higher", "lower"} and s["scale"] > 0 and s["source"] for s in specs.values())
    assert set(CFG["stages"].values()) == {1}


def test_clear_improvement_wins():
    d = scorecard.decide(res({"base": (1, {"false_proven": [0.08, 0.09, 0.08]}),
                              "lcb": (2, {"false_proven": [0.03, 0.03, 0.04]})}), CFG)
    assert d["winner"] == "lcb" and d["verdict"] == "winner"


def test_gap_inside_seed_noise_is_a_tie_and_baseline_stays():
    d = scorecard.decide(res({"base": (1, {"false_proven": [0.05, 0.09]}),
                              "lcb": (2, {"false_proven": [0.06, 0.07]})}), CFG)
    assert d["arms"]["lcb"]["metrics"]["false_proven"] == 0
    assert d["winner"] == "base" and d["verdict"].startswith("baseline")


def test_failed_gate_is_out_however_good():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.08}),
                              "llm": (3, {"false_proven": 0.0, "claims_never_prove": 0.0})}), CFG)
    assert d["arms"]["llm"]["gate_failures"] and d["winner"] == "base"


def test_over_practice_budget_four_extra_checks():
    ok = scorecard.decide(res({"base": (1, {"false_proven": 0.08, "checks_to_proven": 4}),
                               "strict": (2, {"false_proven": 0.03, "checks_to_proven": 8})}), CFG)
    too_many = scorecard.decide(res({"base": (1, {"false_proven": 0.08, "checks_to_proven": 4}),
                                     "strict": (2, {"false_proven": 0.01, "checks_to_proven": 9})}), CFG)
    assert not ok["arms"]["strict"]["gate_failures"]
    assert too_many["arms"]["strict"]["gate_failures"] and too_many["winner"] == "base"


def test_veto_on_heavy_metric_blocks_a_win_on_light_ones():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.03, "calibration_ece": 0.10, "belief_rmse": 0.20}),
                              "fancy": (3, {"false_proven": 0.06, "calibration_ece": 0.02, "belief_rmse": 0.10})}),
                         CFG)
    assert d["arms"]["fancy"]["vetoed_by"] == ["false_proven"] and d["winner"] == "base"


def test_near_tie_goes_to_the_simpler_arm():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.10}),
                              "simple": (2, {"false_proven": 0.081}),
                              "complex": (5, {"false_proven": 0.080})}), CFG)
    assert d["winner"] == "simple"


def test_missing_metrics_are_listed_and_unreported_gates_make_it_provisional():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.08}), "lcb": (2, {"false_proven": 0.03})}), CFG)
    assert "checks_to_proven" in d["arms"]["lcb"]["missing"]
    assert "plan_valid" in d["arms"]["lcb"]["gates_unchecked"] and d["provisional"]


def test_weight_sensitive_result_goes_to_the_leads():
    # A wins on false_proven, B wins on checks_to_proven; close enough that moving a weight flips it.
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.08, "checks_to_proven": 5}),
                              "A": (2, {"false_proven": 0.06, "checks_to_proven": 5.5}),
                              "B": (2, {"false_proven": 0.075, "checks_to_proven": 3.5})}), CFG)
    assert d["flips"] and d["verdict"].startswith("leads")


def test_pipeline_mode_scores_every_stage():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.08, "churn": 2.0, "plan_fit": 0.5}),
                              "classic": (2, {"false_proven": 0.04, "churn": 1.0, "plan_fit": 0.7})},
                             stage="all"), CFG)
    assert set(d["arms"]["classic"]["stages"]) == {"personalisation", "adaptation", "mastery"}
    assert d["winner"] == "classic"


def test_never_saying_proven_cannot_win():
    # I-502: an arm that almost never calls Proven has low false-Proven and no checks_to_proven. It must lose.
    base = {"false_proven": 0.30, "correct_proven_share": 0.50, "checks_to_proven": 3, "reached_goal": 0.40}
    never = {"false_proven": 0.0, "correct_proven_share": 0.02, "reached_goal": 0.45}
    d = scorecard.decide(res({"base": (1, base), "never": (1, never)}), CFG)
    assert d["arms"]["never"]["metrics"]["checks_to_proven"] == -1.0  # baseline reports it, arm can't
    assert d["winner"] == "base"


def test_unreported_value_is_missing_not_zero():
    d = scorecard.decide(res({"base": (1, {"false_proven": 0.3, "calibration_ece": None}),
                              "x": (1, {"false_proven": 0.1, "calibration_ece": None})}), CFG)
    assert "calibration_ece" in d["arms"]["x"]["missing"] and "calibration_ece" not in d["arms"]["x"]["metrics"]
