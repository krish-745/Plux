import ast
import unittest
from pathlib import Path

from .calibration import Snapshot, generate
from .environment import Environment
from .study import ready, replay_irt, select_rule, stage_for


class DynamicStudyTests(unittest.TestCase):
    def test_environment_has_no_candidate_algorithm_imports(self):
        tree = ast.parse(Path(__file__).with_name("environment.py").read_text())
        imports = [ast.unparse(node) for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
        for forbidden in ("predictors", "calibration", "hybrid", "irt", "lkt"):
            self.assertFalse(any(forbidden in value.lower() for value in imports))

    def test_future_background_data_do_not_change_earlier_snapshots(self):
        short, _ = generate(12, "rasch", 0.59, milestones=(0, 8))
        longer, _ = generate(12, "rasch", 0.59, milestones=(0, 8, 24))
        self.assertEqual(short, longer[:2])
        self.assertEqual(short[0].source_events, 0)
        self.assertEqual(short[1].source_events, 48)
        self.assertGreater(sum(short[1].counts.values()), 0)

    def test_irt_replays_past_answers_using_current_snapshot(self):
        a = Snapshot("one", 2, {"a": 0.0}, {"a": 10}, 10)
        b = Snapshot("two", 3, {"a": 1.0}, {"a": 12}, 12)
        one = replay_irt([("a", 1)], a)
        two = replay_irt([("a", 1)], b)
        self.assertNotEqual(one.theta, two.theta)
        self.assertTrue(ready((3, 1, 1.0), [("a", 1)], a, "a", one.variance))
        self.assertFalse(ready((11, 1, 1.0), [("a", 1)], a, "a", one.variance))
        self.assertFalse(ready(None, [("a", 1)], a, "a", one.variance))

    def test_sealed_probe_does_not_change_state(self):
        a, b = Environment(10, "rasch"), Environment(10, "rasch")
        a.initial("student")
        b.initial("student")
        a.response("student", "fresh000", 30, practice=False)
        self.assertEqual(a.response("student", "q000", 1), b.response("student", "q000", 1))
        self.assertEqual(
            a.assessment_probability("student", "fresh001"), b.assessment_probability("student", "fresh001")
        )

    def test_development_can_choose_never_switch(self):
        row = {"irt": 0.1, "lkt": 0.9, "outcome": 1, "exposures": 30, "history_counts": [30] * 10, "variance": 0.1}
        selected, forced, _ = select_rule([row])
        self.assertIsNone(selected)
        self.assertIsNotNone(forced)
        self.assertEqual([stage_for(i) for i in (0, 3, 4, 23)], [0, 0, 1, 5])
