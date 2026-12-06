"""Running mastery scores (SCORE_DESIGN.md): shared evidence policy and S1-S4.

Pure and deterministic. Each class keeps one running score per (learner, L3 skill):
``reset(quiz_score)`` sets the prior, ``update(signal)`` folds in one answer, and
``score()`` / ``ready()`` read it out. Quiz and course grades only shift the prior;
they never make ``ready()`` True on their own.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np


@dataclass(frozen=True)
class Signal:
    at: datetime
    kind: str                 # 'practice' | 'confirm' | 'quiz'
    item_id: str; family: str; fmt: str; n_options: int | None; difficulty: float  # 1..10
    first_correct: bool | None   # first submission grade; None = no submission
    final_correct: bool | None   # last submission grade
    attempts: int                # submissions made
    hints_before_first: int      # hints before the first submission
    hint_kinds: tuple[str, ...]  # 'nudge' | 'step'
    revealed: bool               # solution revealed before a correct submission
    active_ms: int | None        # first attempt active time; None = unknown
    expected_ms: float | None    # per (fmt, difficulty band) median from DEVELOPMENT learners
    first_exposure: bool         # item never shown to this learner before
    quiz_score: float | None     # kind=='quiz': course quiz/grade in 0..1 (no item)


@dataclass
class EvidenceState:
    miss_streak: int = 0                          # consecutive first-attempt misses
    seen: set[str] = field(default_factory=set)   # item ids answered so far


DEFAULT_PARAMS: dict = {
    # Shared evidence policy (SCORE_DESIGN.md).
    "c_nudge": 0.6, "c_step": 0.35, "c_retry": 0.5,
    "w_reveal": 0.5, "w_repeat": 0.5,
    "slow_ratio": 2.0, "t_slow": 0.85,
    "rapid_ratio": 0.2, "w_rapid": 0.5, "rapid_formats": ("mcq", "msq"),
    "m_rep": 1.25,
    # Quiz prior, readiness guard, forgetting.
    "w_quiz": 2.0, "min_real": 3, "half_life_days": 30.0,
    # Ablation switches (True = group on).
    "use_hints": True, "use_time": True, "use_repeat_miss": True,
    "use_forgetting": True, "use_quiz": True, "use_difficulty": True,
}

CLASS_DEFAULTS: dict[str, dict] = {
    "signal_beta": {"prior_a": 1.0, "prior_b": 1.0, "d_gain": 0.5, "bar": 0.80, "bar_lb": 0.70},
    "signal_elo": {"K0": 2.0, "k_decay": 0.1, "slope": 0.5, "bar": 0.80, "min_n": 3.0},
    "signal_bkt": {"p_l0": 0.2, "T": 0.1, "base_g": 0.2, "base_s": 0.1, "bkt_hint": 0.1,
                   "bkt_slow": 0.1, "prior_k": 2.0, "pl_bar": 0.90},
    "signal_grid": {"grid_lo": -4.0, "grid_hi": 4.0, "grid_n": 161, "prior_sd": 1.5,
                    "slope": 0.5, "target_p": 0.8, "tau": 0.4},
}

_CLEAN_DIFFICULTY = 5.5


def _merge(p: dict | None) -> dict:
    return {**DEFAULT_PARAMS, **(p or {})}


def _is_slow(s: Signal, p: dict) -> bool:
    return (p["use_time"] and s.active_ms is not None and s.expected_ms is not None
            and s.expected_ms > 0 and s.active_ms / s.expected_ms > p["slow_ratio"])


def _is_rapid(s: Signal, p: dict) -> bool:
    return (p["use_time"] and s.active_ms is not None and s.expected_ms is not None
            and s.expected_ms > 0 and s.active_ms / s.expected_ms < p["rapid_ratio"]
            and s.fmt.lower() in p["rapid_formats"])


def evidence(s: Signal, state: EvidenceState, p: dict | None = None) -> tuple[float, float]:
    """Graded credit y in [0, 1] and weight w >= 0 for one answer (SCORE_DESIGN.md table).

    Returns (0.0, 0.0) when there is nothing to grade (no submission and not revealed).
    Read-only: call ``advance`` afterwards to move the streak and seen set on.
    """
    if s.kind == "quiz":
        raise ValueError("quiz signals carry no item evidence; they only set the prior")
    p = _merge(p)
    first = s.first_correct if s.first_correct is not None else s.final_correct
    first_miss = s.first_correct is False

    if s.revealed:
        y, w = 0.0, p["w_reveal"]
    elif s.final_correct is True:
        if first is True:
            if p["use_hints"] and s.hints_before_first > 0:
                y = p["c_step"] if "step" in s.hint_kinds else p["c_nudge"]
            else:
                y = 1.0
        else:
            y = p["c_retry"]
        w = 1.0
        if _is_slow(s, p):
            y *= p["t_slow"]
        elif y == 1.0 and _is_rapid(s, p):
            # Rapid MCQ/MSQ success: full credit, half weight. Hinted or retried
            # answers keep their reduced credit (a rapid hint must not raise y).
            w *= p["w_rapid"]
    elif s.final_correct is False:
        y, w = 0.0, 1.0
    else:
        return 0.0, 0.0

    if not s.first_exposure:
        w *= p["w_repeat"]
    if first_miss and p["use_repeat_miss"] and state.miss_streak + 1 >= 2:
        w *= p["m_rep"]
    return float(y), float(w)


def advance(s: Signal, state: EvidenceState) -> None:
    """Move the miss streak and seen set past one graded answer."""
    if s.first_correct is False:
        state.miss_streak += 1
    elif s.first_correct is True:
        state.miss_streak = 0
    state.seen.add(s.item_id)


def _sigmoid(x: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -35.0, 35.0)))


def _beta_ppf(q: float, a: float, b: float, n: int = 4001) -> float:
    """Beta quantile by numeric integration of the density (numpy only, deterministic)."""
    x = np.linspace(0.0, 1.0, n)[1:-1]
    log_norm = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    logpdf = (a - 1.0) * np.log(x) + (b - 1.0) * np.log1p(-x) - log_norm
    pdf = np.exp(logpdf - logpdf.max())
    cdf = np.concatenate([[0.0], np.cumsum((pdf[1:] + pdf[:-1]) / 2.0 * np.diff(x))])
    cdf /= cdf[-1]
    return float(np.interp(q, cdf, x))


class _RunningScore:
    name: str = ""

    def __init__(self, params: dict | None = None):
        known = set(DEFAULT_PARAMS) | set(CLASS_DEFAULTS[self.name])
        unknown = set(params or {}) - known
        if unknown:
            raise ValueError(f"unknown params for {self.name}: {sorted(unknown)}")
        self.p = {**DEFAULT_PARAMS, **CLASS_DEFAULTS[self.name], **(params or {})}
        self.reset()

    # ----- public interface -------------------------------------------------
    def reset(self, quiz_score: float | None = None) -> None:
        self.state = EvidenceState()
        self._last_at: datetime | None = None
        self._n_eff = 0.0
        self._n_real = 0
        q = None
        if self.p["use_quiz"] and quiz_score is not None:
            q = min(1.0, max(0.0, float(quiz_score)))
        self._init_prior(q)

    def update(self, s: Signal) -> None:
        if s.kind == "quiz":
            return  # quiz grades only enter through reset(quiz_score)
        if self._last_at is not None and self.p["use_forgetting"]:
            days = max(0.0, (s.at - self._last_at).total_seconds() / 86400.0)
            self._decay(2.0 ** (-days / self.p["half_life_days"]))
        self._last_at = s.at
        y, w = evidence(s, self.state, self.p)
        advance(s, self.state)
        if w <= 0.0:
            return
        self._apply(s, y, w)
        self._n_eff += w
        if y * w > 0.0:
            self._n_real += 1

    def ready(self) -> bool:
        return self._n_real >= self.p["min_real"] and self._ready_core()

    @property
    def n_eff(self) -> float:
        """Total evidence weight from real answers (the quiz prior is not counted)."""
        return self._n_eff

    def score(self) -> float:
        return float(min(1.0, max(0.0, self._score())))

    # ----- per-class hooks ----------------------------------------------------
    def _init_prior(self, q: float | None) -> None:
        raise NotImplementedError

    def _decay(self, f: float) -> None:
        raise NotImplementedError

    def _apply(self, s: Signal, y: float, w: float) -> None:
        raise NotImplementedError

    def _score(self) -> float:
        raise NotImplementedError

    def _ready_core(self) -> bool:
        raise NotImplementedError


class SignalBeta(_RunningScore):
    """S1 Signal-Beta: Beta(a, b) on success rate, difficulty-weighted, forgetting to prior."""
    name = "signal_beta"

    def _init_prior(self, q):
        a0, b0 = self.p["prior_a"], self.p["prior_b"]
        if q is not None:
            a0 += self.p["w_quiz"] * q
            b0 += self.p["w_quiz"] * (1.0 - q)
        self.prior = (a0, b0)
        self.a, self.b = a0, b0

    def _decay(self, f):
        a0, b0 = self.prior
        self.a = a0 + (self.a - a0) * f
        self.b = b0 + (self.b - b0) * f

    def _apply(self, s, y, w):
        factor = 1.0
        if self.p["use_difficulty"]:
            z = (s.difficulty - _CLEAN_DIFFICULTY) / 4.5
            factor = max(0.1, 1.0 + self.p["d_gain"] * z * (2.0 * y - 1.0))
        self.a += w * factor * y
        self.b += w * factor * (1.0 - y)

    def _score(self):
        return self.a / (self.a + self.b)

    def _ready_core(self):
        return self._score() >= self.p["bar"] and _beta_ppf(0.2, self.a, self.b) >= self.p["bar_lb"]


class SignalElo(_RunningScore):
    """S2 Signal-Elo (Fast-K style): theta on a logit scale, K decays with n_eff."""
    name = "signal_elo"

    def _init_prior(self, q):
        self.prior_theta = 0.0
        if q is not None:
            # One update from theta=0 with weight w_quiz at credit q (medium item, p=0.5).
            self.prior_theta = self.p["K0"] * self.p["w_quiz"] * (q - 0.5)
        self.theta = self.prior_theta

    def _decay(self, f):
        self.theta = self.prior_theta + (self.theta - self.prior_theta) * f

    def _apply(self, s, y, w):
        b = self.p["slope"] * (s.difficulty - _CLEAN_DIFFICULTY) if self.p["use_difficulty"] else 0.0
        p_hat = float(_sigmoid(self.theta - b))
        k_n = self.p["K0"] / (1.0 + self._n_eff * self.p["k_decay"])
        self.theta = float(np.clip(self.theta + k_n * w * (y - p_hat), -8.0, 8.0))

    def _score(self):
        return float(_sigmoid(self.theta))

    def _ready_core(self):
        return self._score() >= self.p["bar"] and self._n_eff >= self.p["min_n"]


class SignalBKT(_RunningScore):
    """S3 Signal-BKT: P(L) with learn rate T; hints raise guess, slow answers raise slip."""
    name = "signal_bkt"

    def _init_prior(self, q):
        pl0 = self.p["p_l0"]
        if q is not None:
            k = self.p["prior_k"]
            pl0 = (self.p["p_l0"] * k + self.p["w_quiz"] * q) / (k + self.p["w_quiz"])
        self.prior_pl = pl0
        self.pl = pl0

    def _decay(self, f):
        self.pl = self.prior_pl + (self.pl - self.prior_pl) * f

    def _apply(self, s, y, w):
        p = self.p
        g = p["base_g"]
        if s.n_options:
            g = max(g, 1.0 / s.n_options)
        if p["use_hints"]:
            g = min(g + p["bkt_hint"] * s.hints_before_first, 0.95)
        slip = p["base_s"] + (p["bkt_slow"] if _is_slow(s, p) else 0.0)
        slip = min(slip, 0.95)
        odds = self.pl / (1.0 - self.pl)
        odds_c = odds * ((1.0 - slip) / g) ** w      # posterior if correct (tempered by w)
        odds_w = odds * (slip / (1.0 - g)) ** w      # posterior if incorrect
        post_c, post_w = odds_c / (1.0 + odds_c), odds_w / (1.0 + odds_w)
        post = y * post_c + (1.0 - y) * post_w        # fractional credit mixes the two
        self.pl = min(1.0 - 1e-6, max(1e-6, post + (1.0 - post) * p["T"]))

    def _score(self):
        return self.pl * (1.0 - self.p["base_s"]) + (1.0 - self.pl) * self.p["base_g"]

    def _ready_core(self):
        return self.pl >= self.p["pl_bar"]


class SignalGrid1PL(_RunningScore):
    """S4 Signal-Grid 1PL: Bayes grid over theta with tempered likelihood and forgetting."""
    name = "signal_grid"

    def _init_prior(self, q):
        p = self.p
        self.grid = np.linspace(p["grid_lo"], p["grid_hi"], int(p["grid_n"]))
        log_prior = -0.5 * (self.grid / p["prior_sd"]) ** 2
        if q is not None:
            pm = _sigmoid(self.grid)
            log_prior = log_prior + p["w_quiz"] * (q * np.log(pm) + (1.0 - q) * np.log1p(-pm))
        self.prior = self._normalise(log_prior)
        self.post = self.prior.copy()

    @staticmethod
    def _normalise(log_w: np.ndarray) -> np.ndarray:
        w = np.exp(log_w - log_w.max())
        return w / w.sum()

    def _decay(self, f):
        self.post = f * self.post + (1.0 - f) * self.prior

    def _apply(self, s, y, w):
        b = self.p["slope"] * (s.difficulty - _CLEAN_DIFFICULTY) if self.p["use_difficulty"] else 0.0
        pm = _sigmoid(self.grid - b)
        log_lik = w * (y * np.log(pm) + (1.0 - y) * np.log1p(-pm))
        self.post = self._normalise(np.log(self.post) + log_lik)

    def _score(self):
        return float(np.sum(self.post * _sigmoid(self.grid)))

    def _ready_core(self):
        threshold = math.log(self.p["target_p"] / (1.0 - self.p["target_p"]))
        return float(self.post[self.grid >= threshold].sum()) >= self.p["tau"]


CLASSES: dict[str, type[_RunningScore]] = {
    cls.name: cls for cls in (SignalBeta, SignalElo, SignalBKT, SignalGrid1PL)
}

# Per-class axes for tuning. Each grid is the class's own bar, crossed with the
# evidence weights (c_nudge/c_step pair and t_slow) and one more class parameter.
_EVIDENCE_AXIS = [{"c_nudge": n, "c_step": s, "t_slow": t}
                  for n, s in [(0.6, 0.35), (0.5, 0.25), (0.7, 0.45)] for t in (0.85, 0.7)]
_GRID_AXES: dict[str, dict[str, list]] = {
    "signal_beta": {"bar": [0.75, 0.80, 0.85], "bar_lb": [0.6, 0.7]},
    "signal_elo": {"bar": [0.75, 0.80, 0.85], "K0": [1.0, 2.0]},
    "signal_bkt": {"pl_bar": [0.85, 0.90, 0.95], "half_life_days": [30.0, 90.0]},
    "signal_grid": {"tau": [0.3, 0.4, 0.5], "half_life_days": [30.0, 90.0]},
}


def make_score(name: str, params: dict | None = None) -> _RunningScore:
    if name not in CLASSES:
        raise KeyError(f"unknown score {name!r}; choose from {sorted(CLASSES)}")
    return CLASSES[name](params)


def param_grid(name: str) -> list[dict]:
    """Small tuning grid (<= 40 candidate dicts) for one class, deterministic order."""
    if name not in _GRID_AXES:
        raise KeyError(f"unknown score {name!r}; choose from {sorted(_GRID_AXES)}")
    axes = _GRID_AXES[name]
    keys = list(axes)
    out = []
    for values in itertools.product(*(axes[k] for k in keys)):
        for ev in _EVIDENCE_AXIS:
            out.append({**dict(zip(keys, values)), **ev})
    assert len(out) <= 40
    return out
