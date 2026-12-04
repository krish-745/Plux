import unittest
from decimal import Decimal

from experiments.knowledge_tracing_study import belief_trajectory, predictors
from experiments.knowledge_tracing_study.forget_se import Event
from experiments.knowledge_tracing_study.replay import split


class BeliefTrajectoryTests(unittest.TestCase):
    def test_grid_and_laplace_states_change_after_evidence(self):
        for model in (predictors.GridIRT(), predictors.LaplaceIRT()):
            before = belief_trajectory.belief(model)
            model.observe(1, 0.0, 0.0)
            after = belief_trajectory.belief(model)
            self.assertGreater(after["mean"], before["mean"])
            self.assertLess(after["variance"], before["variance"])

    def test_first_forecast_does_not_consume_current_answer(self):
        identities = {}
        for i in range(100):
            u = f"learner-{i}"
            identities.setdefault(split(u), u)
        histories = {}
        for _part, user in identities.items():
            histories[(user, "skill")] = [Event(i, user, f"item-{i}", "skill", i, Decimal(i % 2)) for i in range(1, 5)]
        first = belief_trajectory.evaluate(histories, bootstrap_draws=4)
        user = identities["test"]
        old = histories[(user, "skill")][0]
        histories[(user, "skill")][0] = Event(
            old.source_row, old.learner, old.item, old.skill, old.source_order_token, 1 - old.score
        )
        second = belief_trajectory.evaluate(histories, bootstrap_draws=4)
        def initial(result):
            return {
                    r["model"]: r["mean_prediction"] for r in result["by_prior_answers"] if r["prior_answers"] == 0
                }
        self.assertEqual(initial(first), initial(second))
        self.assertEqual(first["test_events"], 4)


if __name__ == "__main__":
    unittest.main()
