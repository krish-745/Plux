import unittest

from experiments.knowledge_tracing_study.audit import id_audit


class AuditTest(unittest.TestCase):
    def test_conflicting_and_identical_duplicate_ids_are_distinguished(self):
        rows = [
            {"user_id": "a", "score": "1"},
            {"user_id": "a", "score": "0"},
            {"user_id": "b", "score": "1"},
            {"user_id": "b", "score": "1"},
            {"user_id": "c", "score": "0"},
        ]
        self.assertEqual(id_audit(rows), {"rows": 5, "distinct_ids": 3, "duplicate_ids": 2, "conflicting_ids": 1})


if __name__ == "__main__":
    unittest.main()
