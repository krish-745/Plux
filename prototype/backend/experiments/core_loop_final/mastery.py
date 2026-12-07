"""Running mastery score for one (learner, skill), with certification.

Vendored for the core-loop package, behaviour unchanged, from:
- experiments/knowledge_tracing_study/proof_gates_v2/scores.py (Signal, evidence(), advance(), EvidenceState,
  DEFAULT_PARAMS, CLASS_DEFAULTS, _RunningScore, SignalElo; the S1, S3, S4 classes, make_score and param_grid
  are dropped), and
- experiments/core_loop/mastery.py (MasteryScore, _unaided_correct, CHOSEN_PARAMS).

Only the S2 Signal-Elo score (Fast-K style: theta on a logit scale, K decays with n_eff) is kept. numpy is replaced
by the math module; the formulas and constants are the same. Chosen params: SCORE_ORDER_kg.json, order "ascending",
algo S2, cuts "0.7" and "0.8".

Adds persistence (``to_dict`` / ``from_dict``) and ``reset`` on MasteryScore for the core loop.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Signal:
    at: datetime
    kind: str                 # 'practice' | 'confirm' | 'quiz'
    item_id: str
    family: str
    fmt: str
    n_options: int | None
    difficulty: float  # 1..10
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
    # read by the B1PL engine (mastery_b1pl.py); S2 ignores them
    b: float | None = None       # the item's IRT difficulty, as the picker uses it (calibrated, else from difficulty)
    c: float = 0.0               # guessing floor
    b_ref: float | None = None   # the skill's typical item b (median over its bank)
    b_hard: float | None = None  # the skill's hard band (2/3 quantile of its bank's b)
    resources_before: int = 0    # lessons/worked examples opened on the skill since the previous answer
    answer_changed: bool = False  # changed the chosen answer before submitting
    timed: bool = False          # answered inside a timed, mock or mixed set
    long_answer: bool = False    # code or long answer (softer retry discount, no time signal)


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
    "signal_elo": {"K0": 2.0, "k_decay": 0.1, "slope": 0.5, "bar": 0.80, "min_n": 3.0},
}

_CLEAN_DIFFICULTY = 5.5

# Chosen S2 params, as core_loop/mastery.py merges them: DEFAULT_PARAMS, then CLASS_DEFAULTS["signal_elo"],
# then the per-cut overrides (SCORE_ORDER_kg.json, orders.ascending.cuts["0.7"|"0.8"].algos.S2.params).
S2_PARAMS_CUT_070: dict = {
    **DEFAULT_PARAMS, **CLASS_DEFAULTS["signal_elo"],
    **{"bar": 0.75, "K0": 2.0, "c_nudge": 0.5, "c_step": 0.25, "t_slow": 0.7},
}
S2_PARAMS_CUT_080: dict = {
    **DEFAULT_PARAMS, **CLASS_DEFAULTS["signal_elo"],
    **{"bar": 0.85, "K0": 1.0, "c_nudge": 0.6, "c_step": 0.35, "t_slow": 0.85},
}
_CUT_PARAMS: dict[float, dict] = {0.70: S2_PARAMS_CUT_070, 0.80: S2_PARAMS_CUT_080}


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


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-min(35.0, max(-35.0, x))))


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
        self.theta = float(min(8.0, max(-8.0, self.theta + k_n * w * (y - p_hat))))

    def _score(self):
        return float(_sigmoid(self.theta))

    def _ready_core(self):
        return self._score() >= self.p["bar"] and self._n_eff >= self.p["min_n"]


def _unaided_correct(s: Signal) -> bool:
    return s.first_correct is True and s.hints_before_first == 0 and not s.revealed and s.first_exposure


class MasteryScore:
    """Mastery for one (learner, skill): S2 Signal-Elo plus the certification gate.

    ``cut`` picks the chosen params (0.70 or 0.80) when ``params`` is None. Pass ``params`` to override.
    """

    def __init__(self, params: dict | None = None, cut: float = 0.70):
        if params is None:
            if cut not in _CUT_PARAMS:
                raise ValueError(f"no chosen params for cut {cut}; have {sorted(_CUT_PARAMS)}")
            params = _CUT_PARAMS[cut]
        self.cut = cut
        self._score = SignalElo(dict(params))
        self._clean = 0
        self._families: set[str] = set()

    def update(self, signal: Signal) -> None:
        if signal.kind == "practice" and _unaided_correct(signal):
            self._clean += 1
            self._families.add(signal.family)
        self._score.update(signal)

    def score(self) -> float:
        return self._score.score()

    def wants_confirm(self) -> bool:
        return self._score.ready() and self._clean >= 2 and len(self._families) >= 2

    def on_confirm(self, signal: Signal) -> bool:
        """True = certify: the gate held before this answer and the confirm is correct and unaided."""
        gate = self.wants_confirm()
        self.update(signal)
        return gate and _unaided_correct(signal)

    def reset(self) -> None:
        """Restart the score (a proven skill lapsed). Params and cut are kept."""
        self._score.reset()
        self._clean = 0
        self._families = set()

    def to_dict(self) -> dict:
        """All internal state as plain JSON-safe types (datetimes as ISO strings, sets as sorted lists)."""
        s = self._score
        params = {k: list(v) if isinstance(v, tuple) else v for k, v in s.p.items()}
        return {
            "cut": self.cut,
            "params": params,
            "theta": float(s.theta),
            "prior_theta": float(s.prior_theta),
            "n_eff": float(s._n_eff),
            "n_real": int(s._n_real),
            "last_at": s._last_at.isoformat() if s._last_at is not None else None,
            "miss_streak": int(s.state.miss_streak),
            "seen": sorted(s.state.seen),
            "clean": int(self._clean),
            "families": sorted(self._families),
        }

    @classmethod
    def from_dict(cls, d: dict) -> MasteryScore:
        params = dict(d["params"])
        if "rapid_formats" in params:
            params["rapid_formats"] = tuple(params["rapid_formats"])
        m = cls(params=params, cut=d["cut"])
        s = m._score
        s.theta = float(d["theta"])
        s.prior_theta = float(d["prior_theta"])
        s._n_eff = float(d["n_eff"])
        s._n_real = int(d["n_real"])
        s._last_at = datetime.fromisoformat(d["last_at"]) if d["last_at"] is not None else None
        s.state = EvidenceState(miss_streak=int(d["miss_streak"]), seen=set(d["seen"]))
        m._clean = int(d["clean"])
        m._families = set(d["families"])
        return m
