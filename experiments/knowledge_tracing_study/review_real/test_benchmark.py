import unittest
from datetime import datetime, timedelta

import numpy as np

from ..replay import split
from .benchmark import evaluate, fit, predict, replay


def records(second):
    at = datetime(2020, 1, 1)
    return {
        "learner": [
            (at, at + timedelta(minutes=1), "1", "question", "skill", 1),
            (at + timedelta(days=5), at + timedelta(days=5, minutes=1), "2", "question", "skill", second),
            (at + timedelta(days=10), at + timedelta(days=10, minutes=1), "3", "question", "skill", 1),
        ]
    }


class ReviewRealTests(unittest.TestCase):
    def test_current_answer_not_used_in_prediction_features(self):
        a, _ = replay(records(0))
        b, _ = replay(records(1))
        for key in ("fsrs_feature", "ladder_feature", "fsrs_due", "ladder_due"):
            self.assertEqual(a[0][key], b[0][key])
        self.assertNotEqual(a[1]["fsrs_feature"], b[1]["fsrs_feature"])

    def test_same_day_and_overlapping_events_excluded(self):
        data = records(1)
        t = data["learner"][0][0]
        data["learner"].append((t + timedelta(hours=1), t + timedelta(hours=1, minutes=1), "4", "question", "skill", 0))
        rows, excluded = replay(data)
        self.assertEqual(len(rows), 2)
        self.assertEqual(excluded["same_day_item_events"], 1)

    def test_calibration_and_learner_holdout(self):
        learners = {k: [] for k in ("train", "development", "test")}
        for i in range(100):
            name = f"sample-{i}"
            learners[split(name)].append(name)
        rows = []
        for group in ("development", "test"):
            for i, name in enumerate(learners[group][:4]):
                for j in range(3):
                    rows.append(
                        {
                            "learner": name,
                            "outcome": (i + j) % 2,
                            "fsrs_feature": float(j),
                            "ladder_feature": float(j),
                            "fsrs_due": j > 0,
                            "ladder_due": j > 1,
                            "fsrs_scheduled_days": 2,
                            "ladder_scheduled_days": 3,
                        }
                    )
        result = evaluate(rows, draws=20)
        self.assertEqual(result["test_learners"], 4)
        self.assertEqual(result["test_events"], 12)
        self.assertAlmostEqual(result["fsrs_minus_ladder_brier"], 0)
        self.assertTrue(np.isfinite(predict(np.array([[1, 1]]), fit(rows, "fsrs"))).all())
