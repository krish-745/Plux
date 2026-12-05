"""The core loop's public API. Callers (an API route, the agent's tools, the simulator) use only this class.

    loop = CoreLoop(PgStore(conn))            # pins item, FSRS, LKT and gate versions for its lifetime
    loop.register_items([...])                # once per bank change; seeds difficulty from the authored 1-10
    d = loop.next_question(learner, skill, now)   # Decision(item_id, mode, model, p, reason)
    loop.record_answer(AnswerEvent(...))      # idempotent on event_id; returns the skill view
    loop.due_reviews(learner, now)            # proven skills whose FSRS review is due
    loop.state(learner, skill, now)           # read only

Nightly (nightly.py): item calibration, FSRS refit, LKT refit, the LKT -> IRT evidence gate. A new CoreLoop picks up
their new versions; one already running keeps the versions it pinned (so one request never mixes versions).
"""

from __future__ import annotations

from datetime import datetime

from . import core
from .config import DEFAULT, LoopConfig
from .core import AnswerEvent, Decision, Item, SkillState
from .items import ItemConfig


class CoreLoop:
    def __init__(self, store, cfg: LoopConfig = DEFAULT, icfg: ItemConfig = ItemConfig()):
        self.store, self.cfg, self.icfg = store, cfg, icfg
        with store.transaction():
            self.v = store.load_versions(icfg)

    def register_items(self, items: list[Item]) -> int:
        with self.store.transaction():
            return self.store.register_items(items, self.icfg)

    def _skill(self, learner_id: str, skill_id: str) -> SkillState:
        return self.store.load_skill(learner_id, skill_id) or SkillState(learner_id, skill_id)

    def next_question(self, learner_id: str, skill_id: str, now: datetime) -> Decision:
        with self.store.transaction():
            g = self.store.lock_learner(learner_id)
            st = self._skill(learner_id, skill_id)
            items = self.store.items_for_skill(skill_id)
            if not items:
                return Decision(None, core.PRACTICE, "none", None, f"no questions registered for {skill_id}")
            stage_before = st.stage
            d = core.next_question(st, g, items, self.v, now, self.icfg, self.cfg)
            if st.stage != stage_before:  # the switch is part of state: record it
                self.store.save_skill(st, core.card_due(st, self.v, self.cfg))
            return d

    def record_answer(self, e: AnswerEvent) -> dict:
        with self.store.transaction():
            if self.store.event_logged(e.event_id):
                st = self._skill(e.learner_id, e.skill_id)
                return dict(core.view(st, self.v, e.at, self.cfg), duplicate=True)
            item = self.store.get_item(e.item_id)
            if item is None:
                raise KeyError(f"unknown item {e.item_id}")
            g = self.store.lock_learner(e.learner_id)
            st = self._skill(e.learner_id, e.skill_id)
            row = core.apply_answer(st, g, item, e, self.v, self.icfg, self.cfg)
            self.store.append_log(row)
            self.store.save_learner(e.learner_id, g)
            self.store.save_skill(st, core.card_due(st, self.v, self.cfg) if st.status == "proven" else None)
            return dict(core.view(st, self.v, e.at, self.cfg), certified=row["certified"], duplicate=False)

    def state(self, learner_id: str, skill_id: str, now: datetime) -> dict:
        with self.store.transaction():
            return core.view(self._skill(learner_id, skill_id), self.v, now, self.cfg)

    def states(self, learner_id: str, now: datetime) -> list[dict]:
        with self.store.transaction():
            return [core.view(st, self.v, now, self.cfg) for st in self.store.load_skills(learner_id)]

    def due_reviews(self, learner_id: str, now: datetime) -> list[dict]:
        """Proven skills with a due FSRS review or a pending review check, most overdue first."""
        out = [s for s in self.states(learner_id, now) if s["review_due_now"] or s["pending"] == core.REVIEW_CONFIRM]
        return sorted(out, key=lambda s: s["review_due_at"] or "")

    def next_skill(self, learner_id: str, ordered_skills: list[str], prerequisites: dict[str, list[str]],
                   now: datetime, prereq_bar: float = 0.60) -> str | None:
        """Helper for a planner: due reviews first, then the first unproven skill (in the given order) whose
        prerequisites are proven or score >= prereq_bar (core_loop/loop.py _focus)."""
        due = self.due_reviews(learner_id, now)
        if due:
            return due[0]["skill_id"]
        views = {s["skill_id"]: s for s in self.states(learner_id, now)}
        for sk in ordered_skills:
            if views.get(sk, {}).get("status") == "proven":
                continue
            ok = all(views.get(p, {}).get("status") == "proven"
                     or views.get(p, {}).get("mastery_score", 0) >= prereq_bar for p in prerequisites.get(sk, []))
            if ok:
                return sk
        return None
