"""The arms of every card-level slot (T020 round 1): A1 mastery, A3 diagnosis, A2 review timing, A6 struggle.

Every arm sees only what the app would see (an `Obs` per answer), never the simulator's hidden state. Every
parameter is fixed here, before any run, and none is copied from sim-1 (no 0.2 guess floor, no 0.15 spread).
Item formats are assumed to be 4-option closed questions, so a format-based guess rate is 0.25 (not sim-1's 0.2).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

GUESS_FORMAT = 0.25  # 1 / options for a 4-option closed item: set by item format, not by the simulator
GRID = [(-60 + i) / 10 for i in range(121)]  # ability grid, logits


def logit(x):
    x = min(max(x, 1e-4), 1 - 1e-4)
    return math.log(x / (1 - x))


def sig(x):
    return 1 / (1 + math.exp(-x))


class _State:
    def state(self):
        b = self.belief()
        inner = self.bar.state() if hasattr(self, "bar") else None
        return (self.proven, None if b is None else round(b, 4), inner)


@dataclass(frozen=True)
class Obs:
    item_id: str
    b: float  # item difficulty on the Elo (logit) scale
    correct: bool
    hinted: bool
    unseen: bool  # an item the student had not seen before
    kind: str  # diag | practice | check | review | quiz
    day: float
    confidence: float = 0.5

    @property
    def alone(self):
        return not self.hinted

    @property
    def score(self):
        return (0.5 if self.hinted else 1.0) if self.correct else 0.0

    @property
    def strong(self):
        # CARD-03: a check passed alone, first try, on an unseen item (a quiz counts as a check)
        return self.kind in ("check", "quiz", "review") and self.correct and self.alone and self.unseen


# ---------------------------------------------------------------- belief models (shared by A1, A3)

class GridPosterior:
    """Rasch (or 3PL with a format guess floor) posterior over ability on a fixed grid. Prior N(mu, sd^2)."""

    def __init__(self, mu=0.0, sd=1.5, guess=0.0, forget_sd_per_day=0.0):
        self.logw = [-((t - mu) ** 2) / (2 * sd ** 2) for t in GRID]
        self.guess, self.fsd, self.last_day = guess, forget_sd_per_day, None

    def p(self, t, b):
        return self.guess + (1 - self.guess) * sig(t - b)

    def _diffuse(self, day):
        """Widen the posterior with idle time (a random walk), so old evidence counts less."""
        if self.fsd and self.last_day is not None and day > self.last_day:
            var = self.fsd ** 2 * (day - self.last_day)
            mu, sd = self.mean_sd()
            k = sd ** 2 / (sd ** 2 + var)  # shrink the log-weights toward flat, keeping the mean
            self.logw = [lw * k for lw in self.logw]
        self.last_day = day if self.last_day is None else max(self.last_day, day)

    def update(self, b, score, day=None):
        if day is not None:
            self._diffuse(day)
        self.logw = [lw + score * math.log(self.p(t, b)) + (1 - score) * math.log(1 - self.p(t, b))
                     for lw, t in zip(self.logw, GRID)]

    def weights(self):
        m = max(self.logw)
        w = [math.exp(x - m) for x in self.logw]
        s = sum(w)
        return [x / s for x in w]

    def mean_sd(self):
        w = self.weights()
        mu = sum(a * t for a, t in zip(w, GRID))
        return mu, math.sqrt(max(0.0, sum(a * (t - mu) ** 2 for a, t in zip(w, GRID))))

    def quantile(self, q):
        acc = 0.0
        for a, t in zip(self.weights(), GRID):
            acc += a
            if acc >= q:
                return t
        return GRID[-1]

    def predict(self, b):
        return sum(a * self.p(t, b) for a, t in zip(self.weights(), GRID))


# ---------------------------------------------------------------- A1: mastery arms
# Interface: observe(o); proven -> bool; belief() -> 0..1 or None; predict(b) -> P(correct) or None.

class PrdBar:
    """A1-a. CARD-09 through the engine's own card_state: two strong passes on different items, one unseen and
    alone, and the latest assessed result on the card is not a miss. No probability, no uncertainty."""
    name, complexity = "prd_bar", 1

    def __init__(self, ctx, card):
        self.ctx, self.card, self.ev = ctx, card, []
        self.T = ctx.T
        leaf = f"card:{card}"
        self.cdef = self.T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
        self.leaf = leaf

    def observe(self, o: Obs):
        import datetime as dt
        strength = "strong" if o.strong else "medium"
        at = dt.datetime(2026, 1, 1) + dt.timedelta(days=o.day, seconds=len(self.ev))
        self.ev.append(self.T.Evidence(id=f"e{len(self.ev)}", leaf=self.leaf, passed=o.correct, strength=strength,
                                       at=at, item_id=o.item_id, unseen=o.unseen, alone=o.alone))

    @property
    def proven(self):
        from engine.cards import card_state
        return card_state(self.cdef, self.ev).proof == "proven"

    def belief(self):
        return None

    def predict(self, b):
        return None

    def state(self):
        """Everything the app would act on: proof state, failing leaves, struggling flag."""
        from engine.cards import card_state
        cs = card_state(self.cdef, self.ev)
        return (cs.proof, cs.failing_leaves, cs.struggling)


class EloModel(_State):
    """A1-c. Online Elo (the engine's K=0.4), Proven when ability maps to >= threshold after >= 3 answers."""
    name, complexity = "elo", 2

    def __init__(self, ctx, card, threshold=0.75, k=0.4):
        self.theta, self.n, self.k, self.th = 0.0, 0, k, threshold

    def observe(self, o):
        self.theta += self.k * (o.score - sig(self.theta - o.b))
        self.n += 1

    @property
    def proven(self):
        return self.n >= 3 and sig(self.theta) >= self.th

    def belief(self):
        return sig(self.theta)

    def predict(self, b):
        return sig(self.theta - b)


class BKT(_State):
    """A1-b. Two-state BKT with fixed textbook priors (no fit: we have no data to fit on). Difficulty-blind.
    Proven at P(L) >= 0.95 (Corbett & Anderson's mastery criterion)."""
    name, complexity = "bkt", 2

    def __init__(self, ctx, card, threshold=0.95, p_init=0.3, p_learn=0.1, p_guess=GUESS_FORMAT, p_slip=0.1):
        self.pl, self.T_, self.g, self.s, self.th, self.n = p_init, p_learn, p_guess, p_slip, threshold, 0

    def observe(self, o):
        c = o.score  # fractional for hinted
        pc = self.pl * (1 - self.s) + (1 - self.pl) * self.g
        post_c = self.pl * (1 - self.s) / pc
        post_w = self.pl * self.s / (1 - pc)
        post = c * post_c + (1 - c) * post_w
        self.pl = post + (1 - post) * self.T_
        self.n += 1

    @property
    def proven(self):
        return self.n >= 3 and self.pl >= self.th

    def belief(self):
        return self.pl  # P(learned), the closest BKT has to a level

    def predict(self, b):
        return self.pl * (1 - self.s) + (1 - self.pl) * self.g


class BarPlusP(_State):
    """A1-d (T010 default). PRD bar, gated by a probability: BKT P(L) >= threshold."""
    name, complexity = "bar_plus_p", 3

    def __init__(self, ctx, card, threshold=0.85):
        self.bar, self.p, self.th = PrdBar(ctx, card), BKT(ctx, card), threshold

    def observe(self, o):
        self.bar.observe(o)
        self.p.observe(o)

    @property
    def proven(self):
        return self.p.pl >= self.th and self.bar.proven

    def belief(self):
        return self.p.belief()

    def predict(self, b):
        return self.p.predict(b)


class BarPlusElo(_State):
    """A1-d variant (tech-2, 2026-11-14): the PRD bar gated by the Elo probability instead of BKT, because fixed
    BKT proves on practice alone. Proven = bar met AND Elo ability maps to >= threshold."""
    name, complexity = "bar_plus_elo", 3

    def __init__(self, ctx, card, threshold=0.8):
        self.bar, self.p, self.th = PrdBar(ctx, card), EloModel(ctx, card), threshold

    def observe(self, o):
        self.bar.observe(o)
        self.p.observe(o)

    @property
    def proven(self):
        return self.p.belief() >= self.th and self.bar.proven

    def belief(self):
        return self.p.belief()

    def predict(self, b):
        return self.p.predict(b)


class BetaLcb(_State):
    """A1-e. Posterior over ability with item difficulty (Rasch, plus the 4-option format guess floor), forgetting
    as posterior widening; Proven needs the PRD bar AND the 25% lower bound of mastery >= goal - margin.
    The plan calls it Beta-Bernoulli + Rasch; a grid posterior is the exact version of the same idea."""
    name, complexity = "beta_lcb", 3

    def __init__(self, ctx, card, threshold=0.60, guess=GUESS_FORMAT):
        self.bar, self.post, self.th = PrdBar(ctx, card), GridPosterior(guess=guess, forget_sd_per_day=0.05), threshold

    def observe(self, o):
        self.bar.observe(o)
        self.post.update(o.b, o.score, o.day)

    @property
    def proven(self):
        return sig(self.post.quantile(0.25)) >= self.th and self.bar.proven

    def belief(self):
        return sig(self.post.mean_sd()[0])

    def predict(self, b):
        return self.post.predict(b)


class KtVariant(_State):
    """A1-f. The prototype's KT engine (experiments/prototype_1/kt_variants.py) with its own gate:
    p_mastery >= 0.85, >= 3 assessments, lcb_25 >= 0.70. Instrument weights: check/quiz 1.2, practice 1.8 (FP §6.3)."""
    complexity = 3
    WEIGHTS = {"diag": 1.2, "check": 1.2, "quiz": 1.2, "review": 1.2, "practice": 1.8}

    def __init__(self, ctx, card, variant="V7_floor_decay", weights=None):
        from experiments.prototype_1_3 import kt_variants as kv
        from experiments.prototype_1_3.schemas import Calibration
        self.kv, self.cfg = kv, kv.VARIANTS[variant]
        self.name = f"kt_{variant.split('_')[0].lower()}"
        self.calib = Calibration()  # the prototype's defaults (cohort mean 0.75)
        self.w = weights or self.WEIGHTS
        self.s = kv.init_skill(self.cfg, card, self.calib)

    def observe(self, o):
        with self.kv.installed(self.cfg):
            # the engine's d_i: positive = easy. Our b is positive = hard, so pass -b.
            self.calib.item_difficulty[o.item_id] = -o.b
            self.s = self.kv.update_skill(self.cfg, self.s, max(0.02, min(0.98, o.score)), self.w[o.kind],
                                          o.item_id, o.day, self.calib)

    @property
    def proven(self):
        return bool(self.s.proficiency_demonstrated)

    def belief(self):
        return self.s.predicted_mean

    def predict(self, b):
        return sig(logit(self.s.predicted_mean) - b)


class PFA(_State):
    """A1-g. Performance factors analysis: logit P = beta + gamma * successes + rho * failures - b.
    Parameters are fitted on a held-out seed (see fit_pfa); Proven when P(correct on a goal-level item) >= 0.75."""
    name, complexity = "pfa", 3
    params = (-1.0, 0.25, 0.05)  # replaced by the fit before scoring

    def __init__(self, ctx, card, threshold=0.75, goal_b=None):
        self.sx = self.fx = 0.0
        self.th = threshold
        self.goal_b = logit(0.7) if goal_b is None else goal_b

    def _lp(self, b):
        beta, gamma, rho = self.params
        return beta + gamma * self.sx + rho * self.fx - b

    def observe(self, o):
        self.sx += o.score
        self.fx += 1 - o.score

    @property
    def proven(self):
        return self.sx + self.fx >= 3 and sig(self._lp(self.goal_b)) >= self.th

    def belief(self):
        return sig(self._lp(0.0))

    def predict(self, b):
        return sig(self._lp(b))


A1_ARMS = {"prd_bar": PrdBar, "bkt": BKT, "elo": EloModel, "bar_plus_p": BarPlusP, "bar_plus_elo": BarPlusElo, "beta_lcb": BetaLcb,
           "kt_v7": lambda c, k, **kw: KtVariant(c, k, "V7_floor_decay", **kw),
           "kt_v0": lambda c, k, **kw: KtVariant(c, k, "V0_baseline", **kw), "pfa": PFA,
           "kt_v6": lambda c, k, **kw: KtVariant(c, k, "V6_all", **kw)}
A1_COMPLEXITY = {"prd_bar": 1, "bkt": 2, "elo": 2, "bar_plus_p": 3, "bar_plus_elo": 3, "beta_lcb": 3, "kt_v7": 4, "kt_v0": 4, "pfa": 3}


# ---------------------------------------------------------------- A6: struggle arms (observe-only detectors)

class Struggle:
    complexity = 1

    def __init__(self):
        self.hist: list[Obs] = []

    def observe(self, o):
        self.hist.append(o)

    def flag(self) -> bool:
        raise NotImplementedError


def _has_run(h, n=3):
    run = 0
    for o in h:
        run = run + 1 if (o.correct and o.alone) else 0
        if run >= n:
            return True
    return False


class EngineTwoOfThree(Struggle):
    """As built (engine/cards.py): 2 of the last 3 assessed attempts failed."""
    name, complexity = "engine_2of3", 1

    def flag(self):
        last = self.hist[-3:]
        return len(last) >= 2 and sum(not o.correct for o in last) >= 2


class Str03(Struggle):
    """A6-a. STR-03: no three right in a row (alone) within the last ten attempts."""
    name, complexity = "str03", 1

    def flag(self):
        return len(self.hist) >= 10 and not _has_run(self.hist[-10:])


class Str03Plus(Struggle):
    """A6-b. STR-03, or heavy hint use (> half of the last 10), or over-confidence (mean confidence exceeds
    accuracy by > 0.3 over the last 10). sim-1 has no response time, so time is not used."""
    name, complexity = "str03_plus", 2

    def flag(self):
        if len(self.hist) < 10:
            return False
        h = self.hist[-10:]
        acc = sum(o.correct for o in h) / 10
        return (not _has_run(h)) or sum(o.hinted for o in h) > 5 or (sum(o.confidence for o in h) / 10 - acc) > 0.3


class WheelSpin(Struggle):
    """A6-d. Beck & Gong 2013: ten or more attempts on the card without ever reaching 3 right in a row."""
    name, complexity = "wheel_spin", 1

    def flag(self):
        return len(self.hist) >= 10 and not _has_run(self.hist)


class LearnedDetector(Struggle):
    """A6-c. Logistic regression on (accuracy, hint share, confidence gap, longest streak) of the last 10,
    fitted on a held-out seed (see a6_struggle.fit)."""
    name, complexity = "learned", 3
    coef = (0.0, 0.0, 0.0, 0.0, 0.0)
    cut = 0.5

    @staticmethod
    def features(h):
        h = h[-10:]
        n = len(h)
        acc = sum(o.correct for o in h) / n
        hint = sum(o.hinted for o in h) / n
        gap = sum(o.confidence for o in h) / n - acc
        run = best = 0
        for o in h:
            run = run + 1 if o.correct else 0
            best = max(best, run)
        return (1.0, acc, hint, gap, best / 10)

    def flag(self):
        if len(self.hist) < 10:
            return False
        z = sum(c * x for c, x in zip(self.coef, self.features(self.hist)))
        return sig(z) >= self.cut


A6_ARMS = {"engine_2of3": EngineTwoOfThree, "str03": Str03, "str03_plus": Str03Plus, "wheel_spin": WheelSpin,
           "learned": LearnedDetector}
