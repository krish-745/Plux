import json
import tempfile
import unittest
from pathlib import Path

from experiments.knowledge_tracing_study.bank_snapshot import create


class SnapshotTest(unittest.TestCase):
    def test_missing_difficulty_is_neutral_and_source_is_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "cs"
            p.mkdir()
            (p / "kg_questions.json").write_text(json.dumps([{"id": "q", "difficulty": None, "format": "mcq"}]))
            (p / "kg_edges.json").write_text(json.dumps([{"src": "q", "dst": "skill", "type": "tests", "w": 1}]))
            output = create(directory)
        self.assertEqual(output["item_count"], 1)
        self.assertEqual(output["items"][0]["initial_b"]["prototype_seed"], 0)
        self.assertEqual(output["items"][0]["calibration_status"], "unverified")
        self.assertEqual(output["items"][0]["skill_tags"], [{"skill_id": "skill", "weight": 1}])
        self.assertIn("cs/kg_edges.json", output["edge_hashes"])
