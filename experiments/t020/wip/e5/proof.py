"""E5 (experiment, behind flags): the D017 proof rule and the review ladder, per student and topic.

NOT the shipped gate. The prototype's V7 gate (p >= 0.85, n >= 3, lcb_25 >= 0.70) proves almost nothing in a run, so
reviews would never trigger. For this experiment a topic is Proven by D017's rule: the CARD-09 bar AND Elo >= 0.85.

  CARD-09 bar   two strong passes on different questions (a strong pass = a quiz item answered right, first try, alone,
                on a question not asked before for this topic), and the latest assessed result not a miss.
  Elo           theta += 0.4 * (score - sigmoid(theta - b)), b = logit(item difficulty); Proven needs sigmoid(theta) >= 0.85.
                (the harness's EloPlus with K = 0.4, no fast-K, no guess term, as the brief says "Elo >= 0.85")
  ladder        reviews at 1, 3, 7, 14, 30, 60, 120 days after Proven (D017). The app meets the student once a week, so
                a review is due when its day <= the session day, and one review per topic per session: after a review the
                ladder moves to the first rung still in the future.
  demotion      CARD-11 ("card11"): one failed review = Review due (retry next session, still unlocks dependents, not
                shown Proven); a second fail in a row = back to Practising (proof state wiped, Elo to 0).
                "one_fail": one failed review = back to Practising.
                "none": no reviews at all (the control).
"""
from __future__ import annotations

import math

LADDER = (1, 3, 7, 14, 30, 60, 120)
ELO_K = 0.4
ELO_BAR = 0.85
PROVEN, REVIEW_DUE, PRACTISING = "Proven", "Review due", "Practising"


def sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def logit(p: float) -> float:
    return math.log(p / (1.0 - p))


class _Topic:
    def __init__(self):
        self.reset()
        self.state = PRACTISING
        self.proven_day = 0.0
        self.rung = 0
        self.reviews_done = 0
        self.fails = 0
        self.seen: set[str] = set()  # question ids ever asked here

    def reset(self):
        self.theta = 0.0
        self.passes: set[str] = set()
        self.last_ok: bool | None = None
        self.state = PRACTISING
        self.fails = 0


class ProofTracker:
    def __init__(self, demotion: str = "card11"):
        assert demotion in ("card11", "one_fail", "none")
        self.demotion = demotion
        self.t: dict[tuple[str, str], _Topic] = {}
        self.log: list[dict] = []  # one row per proof / review / demotion, for the metrics

    def topic(self, sid: str, node: str) -> _Topic:
        return self.t.setdefault((sid, node), _Topic())

    # ---- what the planner and the screen see ----
    def counts_as_proven(self, sid: str, node: str) -> bool:
        """Planner gating: Proven and Review due both unlock dependents and need no lesson."""
        return self.topic(sid, node).state in (PROVEN, REVIEW_DUE)

    def shown_proven(self, sid: str, node: str) -> bool:
        return self.topic(sid, node).state == PROVEN

    # ---- evidence ----
    def observe(self, sid: str, node: str, item_id: str, activity: str, correct: bool, difficulty: float, day: float):
        """A normal assessed answer (not a review). Only a Practising topic can become Proven."""
        t = self.topic(sid, node)
        if t.state != PRACTISING:
            return
        b = logit(difficulty)
        t.theta += ELO_K * ((1.0 if correct else 0.0) - sig(t.theta - b))
        t.last_ok = correct
        if activity == "quiz_item" and correct and item_id not in t.seen:
            t.passes.add(item_id)
        t.seen.add(item_id)
        if len(t.passes) >= 2 and t.last_ok and sig(t.theta) >= ELO_BAR:
            t.state, t.proven_day, t.rung = PROVEN, day, 0
            t.rung = self._next_rung(t, day)
            self.log.append({"sid": sid, "node": node, "day": day, "event": "proven"})

    def _next_rung(self, t: _Topic, day: float) -> int:
        for i, r in enumerate(LADDER):
            if t.proven_day + r > day:
                return i
        return len(LADDER)

    # ---- reviews ----
    def due_reviews(self, sid: str, day: float) -> list[tuple[str, int]]:
        if self.demotion == "none":
            return []
        out = []
        for (s, node), t in sorted(self.t.items()):
            if s != sid or t.state not in (PROVEN, REVIEW_DUE):
                continue
            if t.state == REVIEW_DUE or (t.rung < len(LADDER) and t.proven_day + LADDER[t.rung] <= day):
                out.append((node, t.reviews_done))
        return out

    def review_result(self, sid: str, node: str, passed: bool, day: float) -> str:
        t = self.topic(sid, node)
        t.reviews_done += 1
        before = t.state
        if passed:
            t.fails = 0
            t.state = PROVEN
            t.rung = self._next_rung(t, day)
            self.log.append({"sid": sid, "node": node, "day": day, "event": "review_pass"})
        else:
            t.fails += 1
            if self.demotion == "one_fail" or t.fails >= 2:
                theta_keep = 0.0
                t.reset()
                t.theta = theta_keep
                self.log.append({"sid": sid, "node": node, "day": day, "event": "demoted"})
            else:
                t.state = REVIEW_DUE
                self.log.append({"sid": sid, "node": node, "day": day, "event": "review_due"})
        return t.state
