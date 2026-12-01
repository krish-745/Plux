"""One card, one student, six simulated weeks: the composed loop every T020 round runs.

    diagnose (A3)  ->  practise + checks, mastery decides Proven (A1), struggle detector steps down (A6)
                   ->  once Proven, reviews on the A2 schedule; two failed reviews send the card back (CARD-11)

Fixed protocol (the same for every arm; set before any run):
- Item bank: sim-1's 12 items per card. Items 5..9 (difficulty 0.46..0.75) are the CHECK pool, kept unseen for
  checks; the other 7 (including the two traps) are the PRACTICE pool, used by the diagnostic and practice.
- Sessions on days 1, 3, 5 of each week (18 sessions in 6 weeks). A session is 4 practice items, then one check
  if the tutor's own estimate is >= 0.6. Practice items are picked by a shared tutor Elo, never by the arm under
  test, so in round 1 every arm sees the identical answer stream.
- A check is alone (no hint) on an unseen CHECK item when one is left, otherwise on a seen one (not strong).
- A struggle flag corrects the misconception once and steps the next session's items down; the detector restarts.
- Truth is the simulator's mastery at the moment of each decision (students learn as they answer).
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

from experiments.t020.common import GOAL_LEVEL, HARNESS_BAR, harness
from experiments.t020.models import Obs, sig

CHECK_IDX = range(5, 10)
SESSION_DAYS = [w * 7 + d for w in range(6) for d in (1, 3, 5)]
HORIZON = 42.0
PER_SESSION = 4
CHECK_READY = 0.6
SPACING = float(__import__("os").environ.get("T020_SPACING", "1.8"))  # stand-in spacing effect per passed review


# ---------------------------------------------------------------- simulators

def make_sim(h, seed, card, variant="sim1"):
    H = harness()
    _ensure()
    sim = H.SimStudent.from_hidden(h, run_seed=f"{seed}-{card}")
    if variant == "sim1b":
        sim.__class__ = Sim1b
    elif variant == "sim1_power":
        sim.__class__ = Sim1Power
    elif variant == "sim1_spacing":
        sim.__class__ = Sim1Spacing
    elif variant == "sim1_power_spacing":
        sim.__class__ = Sim1PowerSpacing
    return sim


def _mk_variants():
    H = harness()
    base = H.SimStudent
    model = H.model

    class Sim1b(base):
        """Stand-in second answer model (not sim-2): BKT-family, difficulty-blind. The student 'knows' the card
        with probability = mastery; guess 0.15, slip 0.08 (deliberately unlike the BKT arm's 0.25 / 0.10)."""

        def answer(self, item, day, allow_hint=True):
            m = self.effective(item.card, day)
            hinted = allow_hint and self.rng.random() < self.hint_propensity * (1 - m)
            held = item.trap and self.misconceptions.get(item.card, 0) > 0
            if held and self.rng.random() < model.TRAP_WRONG:
                correct, misc = False, True
            else:
                p = m * (1 - 0.08) + (1 - m) * 0.15
                if hinted:
                    p += 0.3 * (1 - 0.08 - p)
                correct, misc = self.rng.random() < p, False
            conf = min(1.0, max(0.0, m + self.claim_bias + self.rng.gauss(0, 0.08)))
            self._practise(item.card, day, correct)
            return model.Attempt(item.id, item.card, day, correct, hinted, round(conf, 3), misc)

    class Sim1Power(base):
        """sim-1 with power-law forgetting to the same floor, matched at the half-life (for A2's second shape)."""

        def effective(self, card, day):
            m = self.mastery[card]
            last = self.last_day.get(card)
            if last is None or day <= last:
                return m
            floor = m * self.retained_floor
            return floor + (m - floor) * (1 + (day - last) / self.half_life_days) ** -1.0

    class _Spacing:
        """Stand-in spacing effect (not in sim-1): a review passed alone multiplies the half-life by 1.8 (cap 365).
        Fixed before any run; FSRS models stability growth too, so its result here is discounted."""

        def answer(self, item, day, allow_hint=True):
            a = super().answer(item, day, allow_hint)
            if a.correct and not a.hinted:
                self.half_life_days = min(365.0, self.half_life_days * SPACING)
            return a

    class Sim1Spacing(_Spacing, base):
        pass

    class Sim1PowerSpacing(_Spacing, Sim1Power):
        pass

    globals()["Sim1Spacing"], globals()["Sim1PowerSpacing"] = Sim1Spacing, Sim1PowerSpacing
    return Sim1b, Sim1Power


Sim1b = Sim1Power = None


def _ensure():
    global Sim1b, Sim1Power
    if Sim1b is None:
        Sim1b, Sim1Power = _mk_variants()


# ---------------------------------------------------------------- the run record

@dataclass
class Run:
    student: str
    card: str
    start_truth: float
    diag_q: int = 0
    diag_belief: float | None = None
    proven_at: int | None = None  # assessed answers until the first Proven call
    proven_day: float | None = None
    truth_at_proven: float | None = None
    truth_end: float = 0.0
    reviews: int = 0
    lapsed_days: int = 0  # days shown Proven while true mastery is under the goal level
    proven_days: int = 0
    flags: int = 0
    answers: int = 0
    checks: int = 0
    demoted: int = 0
    pred: list = field(default_factory=list)  # (predicted P(correct), outcome) before each answer
    belief_err: list = field(default_factory=list)  # (belief - truth) after each answer


class Tutor:
    """Shared practice picker: Elo on the logit scale. Not an arm; identical for every arm."""

    def __init__(self):
        self.theta = 0.0

    def observe(self, o):
        self.theta += 0.4 * (o.score - sig(self.theta - o.b))


def run_card(h, card, seed, mastery_arm, *, diag=None, struggle=None, review=None, sim_variant="sim1",
             observers=(), stop_on_proven=True, quiz=None, on_answer=None):
    """mastery_arm: an A1 model instance; diag: callable(sim, items, tutor) -> (obs list, belief) or None;
    struggle: an A6 detector instance or None; review: an A2 scheduler instance or None;
    observers: extra A1 models that watch the same stream (round 1 runs every arm on one stream);
    quiz: None | 'strong' | 'weak' - a mid-semester quiz forced on day 21 (PS 'Demonstrating adaptation')."""
    _ensure()
    H = harness()
    items = H.bank[card]
    sim = make_sim(h, seed, card, sim_variant)
    run = Run(h["id"], card, sim.mastery[card])
    seen: set[str] = set()
    tutor = Tutor()
    models = [mastery_arm, *observers]
    track = {id(m): None for m in models}  # first Proven per model: (answers, day, truth)

    run.preds = [[] for _ in models]
    run.berrs = [[] for _ in models]

    def feed(item, day, kind, allow_hint):
        b_item = H.to_elo(item.difficulty)
        ps = [m.predict(b_item) for m in models]
        a = sim.answer(item, day, allow_hint=allow_hint)
        o = Obs(item.id, b_item, a.correct, a.hinted, item.id not in seen, kind, day, a.confidence)
        seen.add(item.id)
        truth = sim.effective(card, day)
        for i, m in enumerate(models):
            if ps[i] is not None:
                run.preds[i].append((ps[i], 1.0 if a.correct else 0.0))
            m.observe(o)
            b = m.belief()
            if b is not None:
                run.berrs[i].append(b - truth)
        tutor.observe(o)
        if on_answer is not None:
            on_answer(sim, o)
        run.answers += 1
        if kind == "check":
            run.checks += 1
        for m in models:
            if track[id(m)] is None and m.proven:
                track[id(m)] = (run.answers, day, sim.effective(card, day), run.checks)
        return o

    practice = [it for i, it in enumerate(items) if i not in CHECK_IDX]
    checks = [it for i, it in enumerate(items) if i in CHECK_IDX]

    if diag is not None:
        obs, belief, nq = diag(sim, practice, feed)
        run.diag_q, run.diag_belief = nq, belief
        if belief is not None:
            tutor.theta = math.log(max(belief, 0.01) / max(1 - belief, 0.01))

    step_down = 0.0
    state = "learning"
    fails_in_review = 0
    next_review = None
    last_use: dict[str, int] = {}
    session_days = set(SESSION_DAYS)

    def prove(day):
        nonlocal state, next_review, fails_in_review
        state, fails_in_review = "proven", 0
        if review is not None:
            review.start(day)
            next_review = review.next_day()

    for d in range(1, int(HORIZON) + 1):
        day = float(d)
        if quiz and d == 21:
            qi = max(checks, key=lambda i: i.difficulty)
            o = Obs(f"quiz:{card}", H.to_elo(qi.difficulty), quiz == "strong", False, True, "quiz", day, 0.5)
            for m in models:
                m.observe(o)
            run.after_quiz = [m.state() for m in models]
            if stop_on_proven and state == "learning" and mastery_arm.proven:
                prove(day)
        if state == "proven":
            if review is not None and next_review is not None and d >= next_review:
                it = checks[run.reviews % len(checks)]
                o = feed(it, day, "review", False)
                run.reviews += 1
                review.record(day, o.correct)
                fails_in_review = 0 if o.correct else fails_in_review + 1
                if fails_in_review >= 2:  # CARD-11: two failed reviews return the card to Practising
                    state, run.demoted = "learning", run.demoted + 1
                else:
                    next_review = review.next_day()
            if state == "proven":
                run.proven_days += 1
                if sim.effective(card, day) < GOAL_LEVEL:
                    run.lapsed_days += 1
                continue
        if d not in session_days:
            continue
        for _ in range(PER_SESSION):
            target = sig(tutor.theta) - step_down
            it = min(practice, key=lambda i: (abs(i.difficulty - target), last_use.get(i.id, -1), i.id))
            last_use[it.id] = run.answers
            o = feed(it, day, "practice", True)
            if struggle is not None:
                struggle.observe(o)
                if struggle.flag():
                    run.flags += 1
                    sim.correct_misconception(card)
                    step_down = 0.2
                    struggle.hist.clear()
            if stop_on_proven and mastery_arm.proven:
                prove(day)
                break
        step_down = max(0.0, step_down - 0.1)
        if state == "learning" and sig(tutor.theta) >= CHECK_READY:
            # the hardest unseen check first: a goal-level unseen variant (CARD-09), then the next hardest
            fresh = sorted((i for i in checks if i.id not in seen), key=lambda i: (-i.difficulty, i.id))
            it = fresh[0] if fresh else checks[run.answers % len(checks)]
            feed(it, day, "check", False)
            if stop_on_proven and mastery_arm.proven:
                prove(day)

    first = track[id(mastery_arm)]
    if first:
        run.proven_at, run.proven_day, run.truth_at_proven = first[:3]
        run.checks_at_proven = first[3]
    run.truth_end = sim.effective(card, HORIZON)
    run.track = track
    return run


# ---------------------------------------------------------------- summaries

def ece(pairs, bins=10):
    if not pairs:
        return None
    tot, n = 0.0, len(pairs)
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        sel = [(p, y) for p, y in pairs if lo <= p < hi or (b == bins - 1 and p == 1.0)]
        if sel:
            tot += len(sel) / n * abs(statistics.mean(p for p, _ in sel) - statistics.mean(y for _, y in sel))
    return tot


def first_proven_stats(firsts, runs):
    """firsts: list of (answers, day, truth) or None, aligned with runs."""
    calls = [f for f in firsts if f]
    n = len(firsts)
    fp = [f[2] < GOAL_LEVEL for f in calls]
    fp8 = [f[2] < HARNESS_BAR for f in calls]
    missed = [f is None and r.truth_end >= HARNESS_BAR for f, r in zip(firsts, runs)]
    return {"proven_share": len(calls) / n if n else 0.0,
            "false_proven": statistics.mean(fp) if fp else None,
            "false_proven_0.8": statistics.mean(fp8) if fp8 else None,
            "checks_to_proven": statistics.mean(f[3] for f in calls) if calls else None,
            "answers_to_proven": statistics.median(f[0] for f in calls) if calls else None,
            "missed_proven": statistics.mean(missed) if n else None,
            "n_proven": len(calls), "n_runs": n}
