import dataclasses
import json

import pytest

from experiments.knowledge_tracing_study import extended_factorial as ext
from experiments.knowledge_tracing_study import gates
from experiments.knowledge_tracing_study import integrated_factorial as original


def test_full_factorial_and_real_gate_implementations():
    matrix = ext.arms()
    assert len(ext.PROOF) >= 12
    assert len(matrix) == len(ext.ROUTING) * len(ext.BELIEF) * len(ext.CALIBRATION) * len(ext.PROOF) * len(ext.REVIEW)
    assert len({tuple(dataclasses.astuple(a)) for a in matrix}) == len(matrix)
    assert {a.proof for a in matrix} == set(ext.PROOF)
    assert all(isinstance(ext.make_gate(name), gates.Gate) for name in ext.PROOF)
    assert len({type(ext.make_gate(name)) for name in ext.PROOF}) >= 12


def test_every_gate_enforces_two_correct_families_and_fresh_evidence():
    for name in ext.PROOF:
        gate = ext.make_gate(name)
        for i in range(12):
            event = gates.Response(str(i), gates.Item(str(i), "f0", ext.VERSION, 0), True, True, True, True, True, True)
            assert gate.update(event)
            assert gate.decision() != "PROVEN"
        assert not gate.update(event)
        event = gates.Response("other", gates.Item("other", "f1", ext.VERSION, 0), True, True, True, True, True, True)
        assert gate.update(event)
        assert {e.item.family for e in gate.events if e.correct} == {"f0", "f1"}


def test_all_gate_runs_respect_bank_and_probes():
    public, hidden, probes = ext.bank(12)
    assert set(hidden).isdisjoint(p.id for p in probes)
    assert {p.skill for p in public} == set(ext.SKILLS)
    for skill in ext.SKILLS:
        assert {p.family for p in public if p.skill == skill and p.id.startswith("proof-")} == {"f0", "f1"}
    for name in ext.PROOF:
        run = ext.run_arm(ext.Arm("target", "elo", "authored", name, "leitner"), 7, slots=12)
        assert len(run["trace"]) == 12
        assert len({t["item"] for t in run["trace"]}) == 12
        assert all(t["skill"] in ext.SKILLS and hidden[t["item"]].skill == t["skill"] for t in run["trace"])
        assert {p["item"] for p in run["probes"]} == {p.id for p in probes}
        assert not {p["item"] for p in run["probes"]} & {t["item"] for t in run["trace"]}


def test_original_runner_equivalence_and_no_global_mutation():
    before = original.make_gate
    for name in ("fixed", "grid"):
        a = ext.Arm("target", "grid", "authored", name, "leitner")
        b = original.Arm(**dataclasses.asdict(a))
        assert ext.run_arm(a, 4, slots=12) == original.run_arm(b, 4, slots=12)
    assert original.make_gate is before


def test_streamed_aggregate_matches_direct_runs():
    result = ext.benchmark(seeds=(1,), families=("continuous",), memories=("power",), slots=3)
    assert result["counts"]["runs"] == len(ext.arms())
    assert "runs" not in result
    baseline = ext.run_arm(ext.arms()[0], 1, slots=3)
    for i in (0, 1, len(ext.arms()) - 1):
        run = ext.run_arm(ext.arms()[i], 1, slots=3)
        row = result["summaries"][i]
        assert row["n"] == 1
        assert row["fresh_accuracy"] == run["fresh_accuracy"]
        assert row["paired_fresh_accuracy_difference_vs_first"] == pytest.approx(
            run["fresh_accuracy"] - baseline["fresh_accuracy"]
        )
    json.dumps(result, allow_nan=False)


def test_default_configuration_and_invalid_input():
    assert len(ext.FAMILIES) == 4
    assert ext.benchmark.__defaults__[0] == (1, 2, 3)
    for kw in ({"seeds": (1, 1)}, {"slots": 0}, {"families": ("bad",)}, {"memories": ()}):
        with pytest.raises(ValueError):
            ext.benchmark(**kw)
