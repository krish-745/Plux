import csv
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from experiments.knowledge_tracing_study import empirical_replay_matrix as matrix
from experiments.knowledge_tracing_study import empirical_world, forget_se


def ids(part, n):
    return [str(i) for i in range(10000) if empirical_world.split(str(i)) == part][:n]


def write_data(path, holdout_score="0"):
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["log_id", "user_id", "qid", "sequence_id", "correct"])
        for index, learner in enumerate(ids("train", 12)):
            for j in range(6):
                writer.writerow([j, learner, f"i{j % 3}", "s", (index + j) % 2])
        for learner in ids("test", 2) + ids("development", 2):
            writer.writerow([1, learner, "private-item", "s", holdout_score])


class MatrixTest(unittest.TestCase):
    def test_artificial_order_is_reproducible_and_partitions_disjoint(self):
        learner = ids("train", 1)[0]
        events = [forget_se.Event(9, learner, f"i{i}", "s", i, Decimal(i % 2)) for i in range(10)]
        world = empirical_world.EmpiricalWorld(events)
        a, _ = matrix.make_histories(world, 5, 7, "train")
        self.assertEqual(a, matrix.make_histories(world, 5, 7, "train")[0])
        b, _ = matrix.make_histories(world, 5, 7, "test")
        self.assertFalse({u for u, _ in a} & {u for u, _ in b})
        self.assertNotEqual(a, matrix.make_histories(world, 5, 8, "train")[0])

    def test_matrix_fixed_population_no_real_holdout_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            write_data(a, "0")
            write_data(b, "1")
            one = matrix.run(a, 13, 16, 12, 10)
            two = matrix.run(b, 13, 16, 12, 10)
            one.pop("source_sha256")
            two.pop("source_sha256")
            self.assertEqual(one, two)
            self.assertEqual(len(one["results"]), 48)
            self.assertEqual({r["n"] for r in one["results"]}, {one["counts"]["test"]["binary_events"]})
            self.assertNotIn("private-item", json.dumps(one))
            self.assertIn("artificial", one["status"])
            json.dumps(one, allow_nan=False)

    def test_prediction_precedes_observation_and_partial_excluded(self):
        learner = ids("train", 1)[0]
        world = empirical_world.EmpiricalWorld([forget_se.Event(1, learner, "x", "s", 1, Decimal("0.5"))])
        histories, excluded = matrix.make_histories(world, 3, 3, "test")
        self.assertEqual(histories, {})
        self.assertEqual(excluded, 3)

        class CheckModel:
            def __init__(self, *args):
                self.ready = True

            def predict(self, *args):
                self.assert_ready()
                self.ready = False
                return 0.5

            def assert_ready(self):
                if not self.ready:
                    raise AssertionError("prediction missing observation")

            def observe(self, *args):
                if self.ready:
                    raise AssertionError("outcome observed before prediction")
                self.ready = True

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.csv"
            write_data(path)
            with patch.object(matrix, "GridIRT", CheckModel):
                result = matrix.run(path, 1, 8, 6, 5)
            self.assertEqual(len(result["results"]), 48)


if __name__ == "__main__":
    unittest.main()
