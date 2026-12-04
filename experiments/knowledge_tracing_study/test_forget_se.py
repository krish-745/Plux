import tempfile
import unittest
from pathlib import Path

from experiments.knowledge_tracing_study.forget_se import load


class AdapterTest(unittest.TestCase):
    def test_partial_credit_is_not_invented_as_binary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            path.write_text("user_id,qid,sequence_id,log_id,correct\n1,2,3,4,0.7\n1,3,3,5,1\n")
            events = load(path)
            self.assertIsNone(events[0].binary_outcome)
            self.assertEqual(events[1].binary_outcome, 1)

    def test_invalid_scores_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            path.write_text("user_id,qid,sequence_id,log_id,correct\n1,2,3,4,2\n")
            with self.assertRaises(ValueError):
                load(path)
