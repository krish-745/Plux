from experiments.knowledge_tracing_study.decision_gate_benchmark import run


def test_fixed_bank_experiment_is_reproducible():
    result = run((9,), learners_per_world=2, steps=4)
    assert result == run((9,), learners_per_world=2, steps=4)
    for world in result["by_world"].values():
        for row in world.values():
            assert row["learners"] == 2
            assert row["false_proofs"] <= row["proven"]
