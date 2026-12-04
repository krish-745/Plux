import csv
from pathlib import Path

from experiments.knowledge_tracing_study import empirical_world, fidelity_gate


def test_thresholds_derive_only_from_train_and_development(tmp_path: Path):
    groups = {
        s: [str(i) for i in range(500) if empirical_world.split(str(i)) == s][:4]
        for s in ("train", "development", "test")
    }
    path = tmp_path / "events.csv"

    def write(test_score):
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["user_id", "qid", "sequence_id", "log_id", "correct"])
            for split, users in groups.items():
                for user in users:
                    for item in range(3):
                        writer.writerow([user, item, 1, item, test_score if split == "test" else item % 2])

    write(1)
    first = fidelity_gate.run(path)
    write(0)
    second = fidelity_gate.run(path)
    assert first["fixed_thresholds"] == second["fixed_thresholds"]
    assert first["real_train_vs_development"] == second["real_train_vs_development"]
