import dataclasses
import json

import pytest

from experiments.knowledge_tracing_study import integrated_factorial as sim


def test_factorial_and_matched_budget_and_sealed_probes():
    report = sim.benchmark(seeds=(7,), families=("continuous",), memories=("power",), slots=12)
    assert len(report["runs"]) == 128
    assert len({tuple(r["arm"].values()) for r in report["runs"]}) == 128
    probe_ids = {p["item"] for p in report["runs"][0]["probes"]}
    for run in report["runs"]:
        assert len(run["trace"]) == 12
        assert [t["kind"] for t in run["trace"]] == ["practice", "proof", "review"] * 4
        assert len({t["item"] for t in run["trace"]}) == 12
        assert {p["item"] for p in run["probes"]} == probe_ids
        assert not probe_ids.intersection(t["item"] for t in run["trace"])
    assert "uncalibrated toy" in report["label"]
    assert report["summaries"][0]["paired_fresh_accuracy_difference_vs_first"] == 0


def test_reproducible_and_common_noise():
    arm = sim.arms()[0]
    a = sim.run_arm(arm, 13, slots=12)
    b = sim.run_arm(arm, 13, slots=12)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    other = sim.run_arm(arm, 14, slots=12)
    assert a != other


def test_selector_sees_only_public_metadata():
    public, hidden, sealed = sim.bank(6)
    assert set(dataclasses.asdict(public[0])) == {"id", "skill", "family", "authored"}
    assert not set(hidden).intersection(x.id for x in sealed)
    model = sim.predictors.Elo()
    pool = [p for p in public if p.skill == "s0" and p.id.startswith("practice-")]
    first = sim.choose_item(pool, model, "target", "authored")
    hidden[first.id] = dataclasses.replace(hidden[first.id], difficulty=1.0)
    assert sim.choose_item(pool, model, "target", "authored") == first


def test_components_change_real_decisions_and_models():
    candidates = [sim.Candidate("a", "s0", "f0", 1.0), sim.Candidate("b", "s0", "f1", -1.0)]
    model = sim.predictors.Elo()
    assert sim.choose_item(candidates, model, "fixed", "authored").id == "a"
    assert sim.choose_item(candidates, model, "target", "authored").id == "b"
    assert sim.choose_item(candidates, model, "target", "neutral").id == "a"
    assert type(sim.make_gate("fixed")) is not type(sim.make_gate("grid"))
    assert sim.Scheduler("round_robin", sim.SKILLS).policy != sim.Scheduler("leitner", sim.SKILLS).policy
    assert type(sim.predictors.Elo()) is not type(sim.predictors.GridIRT())


def test_bad_inputs_rejected():
    with pytest.raises(ValueError):
        sim.Arm("invalid", "elo", "neutral", "fixed", "leitner")
    with pytest.raises(ValueError):
        sim.run_arm(sim.arms()[0], 1, slots=0)
    with pytest.raises(ValueError):
        sim.benchmark(seeds=(1, 1))


@pytest.mark.parametrize(
    "component,value,seed",
    [
        ("routing", "fixed", 1),
        ("belief", "grid", 4),
        ("calibration", "neutral", 1),
        ("proof", "grid", 1),
        ("review", "leitner", 1),
    ],
)
def test_each_component_can_change_closed_loop_trace(component, value, seed):
    base = sim.Arm("target", "elo", "authored", "fixed", "round_robin")
    a = sim.run_arm(base, seed, slots=45)
    b = sim.run_arm(dataclasses.replace(base, **{component: value}), seed, slots=45)

    def decisions(r):
        return [(row["item"], row["proven"]) for row in r["trace"]]

    assert decisions(a) != decisions(b)
    assert len(a["trace"]) == len(b["trace"]) == 45
