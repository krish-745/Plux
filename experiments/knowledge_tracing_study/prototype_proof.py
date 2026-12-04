"""Replay the checked-in Prototype 2 belief and mastery rule on proof events.

This is source-level reproduction of its pure belief and mastery functions on a
fixed proof-only stream, not a claim about the deployed service. Decay, practice
history, prior seeding, due-review transitions and persistence are not replayed.
"""

from dataclasses import replace

from experiments.prototype_2 import belief, mastery
from experiments.prototype_2.config import Config

from .gates import Gate


class PrototypeProof(Gate):
    def __init__(self, version, available_families, *, theta=0.0, variance=1.0, b_ref=0.0, require_two_families=False):
        super().__init__(version, available_families)
        if variance <= 0 or type(require_two_families) is not bool:
            raise ValueError("positive variance and boolean common-bar setting required")
        self.initial = mastery.SkillState("research", "research", theta, variance, b_ref)
        self.cfg = Config()
        self.require_two_families = require_two_families

    def state(self):
        state = self.initial
        for event in self.events:
            item = event.item
            update = belief.update(
                state.theta,
                state.var,
                int(event.correct),
                1.0,
                item.discrimination,
                item.difficulty,
                item.guess,
                self.cfg,
            )
            passed = state.passed_items + ((item.id,) if event.correct else ())
            state = replace(
                state,
                theta=update.theta,
                var=update.var,
                passed_items=passed,
                last_was_miss=not event.correct,
                n_answers=state.n_answers + 1,
            )
        return state

    def statistic(self):
        state = self.state()
        return belief.mastery(state.theta, state.var, state.b_ref, self.cfg)[1]

    def passes(self):
        state = self.state()
        return mastery.meets_proof(state, state.var, self.cfg)

    def decision(self):
        if self.require_two_families:
            return super().decision()
        return "PROVEN" if self.passes() else "PROVISIONAL"
