import unittest
from datetime import datetime, timedelta
from decimal import Decimal

from ..forget_se import Event
from ..replay import split
from .assist_benchmark import convert
from .benchmark import is_heldout_item, is_heldout_skill, rows_for
from .model import PFA, fit


def training_learners(n):
    return [u for i in range(200) if split(u := f"pfa-user-{i}") == "train"][:n]


class PfaTest(unittest.TestCase):
    def test_overlapping_assistments_events_do_not_enter_history(self):
        start = datetime(2020, 1, 1)
        records = {
            "user": [
                (start, start + timedelta(minutes=10), "a", "item-a", "skill", 1),
                (start + timedelta(minutes=5), start + timedelta(minutes=6), "b", "item-b", "skill", 0),
                (start + timedelta(minutes=11), start + timedelta(minutes=12), "c", "item-c", "skill", 1),
            ]
        }
        histories, counts = convert(records)
        self.assertEqual([event.item for event in histories[("user", "skill")]], ["item-a", "item-c"])
        self.assertEqual(counts["excluded_overlapping"], 1)

    def test_unseen_skill_uses_pooled_coefficients(self):
        pooled = PFA((), (0.1, -0.3, 0.5, -0.4), False, 0.25, 1, True, 0)
        skilled = PFA(("seen",), (0.1, -0.3, 0.5, -0.4, 1, 1, 1), True, 0.25, 1, True, 0)
        self.assertAlmostEqual(pooled.predict("unseen", 2, 1, 0.5), skilled.predict("unseen", 2, 1, 0.5))
        self.assertGreaterEqual(skilled.predict("seen", 0, 0, 0), 0.25)

    def test_train_fitting_cross_fits_current_learner(self):
        a, b = training_learners(2)

        def make(y):
            return {
                (a, "s"): [Event(1, a, "item", "s", 1, Decimal(y))],
                (b, "s"): [Event(2, b, "item", "s", 1, Decimal(1))],
            }

        before = next(r for r in rows_for(make(0), "train") if r["learner"] == a)
        after = next(r for r in rows_for(make(1), "train") if r["learner"] == a)
        self.assertEqual(before["difficulty"], after["difficulty"])
        self.assertEqual(before["successes"], 0)
        self.assertEqual(before["failures"], 0)

    def test_heldout_items_never_update_training_history(self):
        user = training_learners(1)[0]
        cold = next(f"item-{i}" for i in range(100) if is_heldout_item(f"item-{i}"))
        warm = next(f"item-{i}" for i in range(100) if not is_heldout_item(f"item-{i}"))
        history = {
            (user, "skill"): [
                Event(1, user, cold, "skill", 1, Decimal(1)),
                Event(2, user, warm, "skill", 2, Decimal(0)),
            ]
        }
        rows = rows_for(history, "train", cold=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["successes"], 0)
        self.assertEqual(rows[0]["failures"], 0)

    def test_heldout_skill_excludes_training_and_item_statistics(self):
        user = training_learners(1)[0]
        skill = next(f"skill-{i}" for i in range(100) if is_heldout_skill(f"skill-{i}"))
        history = {(user, skill): [Event(1, user, "item", skill, 1, Decimal(1))]}
        self.assertEqual(rows_for(history, "train", skill_cold=True), [])

    def test_fitted_probabilities_learn_from_successes(self):
        rows = [
            {"skill": "s", "successes": i % 4, "failures": 0, "difficulty": 0.0, "outcome": int(i % 4 > 0)}
            for i in range(80)
        ]
        model = fit(rows, specific=True, penalty=0.001, skill_penalty=0.1, max_iter=1200)
        self.assertGreater(model.predict("s", 3, 0, 0), model.predict("s", 0, 0, 0))
        self.assertTrue(0 <= model.predict("other", 0, 0, 0) <= 1)
