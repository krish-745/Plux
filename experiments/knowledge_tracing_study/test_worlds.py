import unittest
from dataclasses import asdict

from experiments.knowledge_tracing_study.worlds import Action, Item, World


class WorldTest(unittest.TestCase):
    def setUp(self):
        self.item = Item("q1", "algebra", "linear", 0.5, "arithmetic")
        self.skills = {"algebra": 0.3, "arithmetic": 0.8, "geometry": 0.5}

    def world(self, family="continuous", **kwargs):
        return World(family, 17, "learner", self.skills, **kwargs)

    def test_reproducible_and_truth_separate(self):
        action = Action(self.item, 1, "event-1", help=True)
        a, b = self.world().step(action)
        self.assertEqual((a, b), self.world().step(action))
        self.assertNotIn("success_probability", asdict(a))
        self.assertNotIn("skill_strength", asdict(a))
        self.assertIsNotNone(a.assisted_correct)
        self.assertTrue(0 < b.success_probability < 1)

    def test_clone_probe_and_keyed_noise(self):
        world = self.world()
        probe = Action(self.item, 3, "probe", practice=False)
        self.assertEqual(world.probe(probe), world.probe(probe))
        self.assertEqual(world.step(probe), self.world().step(probe))
        # Earlier unrelated actions cannot shift the noise for a fixed key.
        a, b = self.world(), self.world()
        other = Item("other", "geometry", "geometry")
        a.step(Action(other, 1, "other"))
        self.assertEqual(a.step(Action(self.item, 3, "same")), b.step(Action(self.item, 3, "same")))

    def test_mechanisms_and_memory_are_distinct(self):
        action = Action(self.item, 20, "probe", practice=False)
        ps = [self.world(f).probe(action)[1].success_probability for f in ("continuous", "competency", "memorizer")]
        self.assertEqual(len(set(ps)), 3)
        self.assertNotEqual(
            self.world(memory="power").probe(action)[1].recall, self.world(memory="mixture").probe(action)[1].recall
        )

    def test_learning_and_negative_control(self):
        for family in ("continuous", "competency", "no_learning"):
            world = self.world(family)
            before = world.step(Action(self.item, 0, "practice"))[1]
            after = world.probe(Action(self.item, 0, "probe", practice=False))[1]
            if family == "no_learning":
                self.assertEqual(before.skill_strength, after.skill_strength)
                self.assertEqual(before.recall, after.recall)
            else:
                self.assertGreater(after.skill_strength, before.skill_strength)

    def test_memorizer_does_not_transfer_to_new_item(self):
        world = self.world("memorizer", forgetting_rate=0)
        world.step(Action(self.item, 0, "practice"))
        repeat = world.probe(Action(self.item, 1, "repeat", practice=False))[1]
        novel = Item("new", "algebra", "linear", 0.5, "arithmetic")
        transfer = world.probe(Action(novel, 1, "transfer", practice=False))[1]
        self.assertGreater(repeat.success_probability, transfer.success_probability)

    def test_input_and_temporal_validation(self):
        world = self.world()
        world.step(Action(self.item, 2, "one"))
        for action in (
            Action(self.item, 1, "two"),
            Action(self.item, 3, "one"),
            Action(Item("x", "missing", "f"), 3, "three"),
        ):
            with self.assertRaises(ValueError):
                world.step(action)
        with self.assertRaises(ValueError):
            world.probe(Action(self.item, 3, "p"))
        with self.assertRaises(ValueError):
            Item("x", "s", "f", float("nan"))
        with self.assertRaises(ValueError):
            self.world(forgetting_rate=-1)


if __name__ == "__main__":
    unittest.main()
