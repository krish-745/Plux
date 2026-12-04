import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.assistments_benchmark import run


class AssistmentsBenchmarkTest(unittest.TestCase):
    def test_small_zip_reports_splits_and_no_mastery_claim(self):
        fields = [
            "problem_log_id",
            "user_id",
            "problem_id",
            "skill_id",
            "correct",
            "original",
            "hint_count",
            "attempt_count",
            "bottom_hint",
            "start_time",
            "problem_type",
        ]
        buf = io.StringIO(newline="")
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for i in range(100):
            writer.writerow(
                dict(
                    problem_log_id=str(i),
                    user_id=str(i),
                    problem_id="q",
                    skill_id="s",
                    correct=str(i % 2),
                    original="1",
                    hint_count="0",
                    attempt_count="1",
                    bottom_hint="0",
                    start_time="2012-01-01 12:00:00",
                    problem_type="algebra",
                )
            )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("input.csv", buf.getvalue())
            report = run(path, limit=100)
        self.assertEqual(report["source_rows_read"], 100)
        self.assertGreater(report["test_learners"], 0)
        self.assertIn("filtering on final attempt", " ".join(report["limitations"]))
