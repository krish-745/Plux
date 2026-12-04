import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.assistments_sample import audit, sample_user


class FullSampleTest(unittest.TestCase):
    def test_reproducible_hash_and_full_sample(self):
        self.assertEqual(sample_user("u"), sample_user("u"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("data.csv", "user_id,problem_log_id,skill_id,actions\nu,1,s,\nu,1,t,\n")
            result = audit(path, modulus=1)
        self.assertEqual(result["source_rows_scanned"], 2)
        self.assertEqual(result["sampled_unique_events"], 1)
        self.assertEqual(result["events_with_multiple_skill_tags"], 1)
