import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.course_quiz_benchmark import run


class CourseQuizBenchmarkTest(unittest.TestCase):
    def test_static_binary_comparison_discloses_conditioning(self):
        output = io.StringIO(newline="")
        fields = ["StudentId", "Skill", "Item", "ArchievedPoints", "TotalPoints", "Attempt", "Quiz"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for n in range(100):
            writer.writerow(
                {
                    "StudentId": str(n),
                    "Skill": "s",
                    "Item": "q",
                    "ArchievedPoints": n % 2,
                    "TotalPoints": 1,
                    "Attempt": 1,
                    "Quiz": "L1",
                }
            )
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / "source.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("scripts/python/Lernstandquiz1Transform2023.csv", output.getvalue())
            report = run(archive)
        self.assertEqual(report["eligible_binary_rows"], 100)
        self.assertEqual(report["metrics"]["neutral"]["brier"], 0.25)
        self.assertIn("conditioning on score", " ".join(report["limitations"]))
