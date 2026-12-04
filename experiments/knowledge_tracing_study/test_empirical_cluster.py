import csv

from experiments.knowledge_tracing_study import empirical_cluster, empirical_world


def test_block_sample_is_deterministic_and_aggregated(tmp_path):
    path = tmp_path / "rows.csv"
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["user_id", "qid", "sequence_id", "log_id", "correct"])
        for part in ("train", "development", "test"):
            user = next(str(i) for i in range(100) if empirical_world.split(str(i)) == part)
            writer.writerow([user, "q", "s", 1, 1])
    result = empirical_cluster.run(path)
    assert result == empirical_cluster.run(path)
    assert result["test_learners"] == 1
    assert "resampled-" not in str(result)
