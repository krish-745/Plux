import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from experiments.knowledge_tracing_study import fidelity, forget_se
from experiments.knowledge_tracing_study.replay import split


def event(learner, item, skill, score):
    return forget_se.Event(2, learner, item, skill, 0, Decimal(score))


class FidelityTest(unittest.TestCase):
    def test_empirical_distributions_and_distances(self):
        real = fidelity.summarize([event("a", "x", "s", "0"), event("a", "x", "s", ".5"), event("b", "y", "t", "1")])
        other = fidelity.summarize([event("c", "x", "s", "1")])
        self.assertEqual(real["score_counts"], {"0": 1, "1": 1, "partial": 1})
        self.assertEqual(real["score_distribution"], [0, 0.5, 1])
        self.assertEqual(real["learner_distributions"]["repeated_item_fraction"], [0, 0.5])
        self.assertEqual(real["learner_distributions"]["binary_success_rate_per_learner"], [0, 1])
        self.assertAlmostEqual(fidelity.compare(real, other)["score_wasserstein"], 0.5)
        self.assertAlmostEqual(fidelity.compare(real, other)["score_category_total_variation"], 2 / 3)
        self.assertIsNone(fidelity.compare(fidelity.summarize([]), other)["score_wasserstein"])
        self.assertEqual(fidelity.wasserstein([0, 1], [0, 0, 1, 1]), 0)

    def test_report_split_and_cli(self):
        ids = {
            part: [str(i) for i in range(100) if split(str(i)) == part][:3] for part in ("train", "development", "test")
        }
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            output = Path(directory) / "report.json"
            rows = ["user_id,qid,sequence_id,log_id,correct"]
            for _part, learners in ids.items():
                for learner in learners:
                    rows.extend([f"{learner},q1,s,2,0.5", f"{learner},q2,s,1,1"])
            source.write_text("\n".join(rows) + "\n")
            report = fidelity.run(source, seed=7)
            self.assertEqual(report, fidelity.run(source, seed=7))
            self.assertEqual(report["sample_counts"]["test"]["learners"], 3)
            self.assertEqual(report["sample_counts"]["synthetic"]["score_counts"]["partial"], 0)
            self.assertEqual(report["sample_counts"]["test"]["score_counts"]["partial"], 3)
            self.assertTrue(any("not verified chronology" in s for s in report["limitations"]))
            # Altering held-out responses must never affect the generated sample.
            changed = [line.replace(",0.5", ",0") if line.split(",")[0] in ids["test"] else line for line in rows]
            source.write_text("\n".join(changed) + "\n")
            altered = fidelity.run(source, seed=7)
            self.assertEqual(report["sample_counts"]["synthetic"], altered["sample_counts"]["synthetic"])
            self.assertNotEqual(report["sample_counts"]["test"], altered["sample_counts"]["test"])
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "experiments.knowledge_tracing_study.fidelity",
                    "--forget-se",
                    str(source),
                    "--output",
                    str(output),
                    "--seed",
                    "7",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(json.loads(output.read_text()), altered)

    def test_requires_train_and_test(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"
            path.write_text("user_id,qid,sequence_id,log_id,correct\n")
            with self.assertRaisesRegex(ValueError, "training and one test"):
                fidelity.run(path)


if __name__ == "__main__":
    unittest.main()
