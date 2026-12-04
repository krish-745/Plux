import json
import tempfile
import unittest
from pathlib import Path

from experiments.knowledge_tracing_study.bank_inventory import inventory


class InventoryTest(unittest.TestCase):
    def test_counts_duplicates_and_missing_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cs"
            path.mkdir()
            (path / "kg_questions.json").write_text(
                json.dumps(
                    [{"id": "q1", "format": "mcq", "difficulty": 4}, {"id": "q1", "format": "mcq", "difficulty": None}]
                )
            )
            result = inventory(directory)
            self.assertEqual(result["duplicate_id_rows"], 1)
            self.assertEqual(result["numeric_1_to_10_difficulty_rows"], 1)
