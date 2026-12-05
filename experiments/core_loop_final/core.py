"""The core loop's decisions, as pure functions over plain state. No database here: engine.py loads and saves.

One (learner, skill) moves through:
  new -> practising --(S2 ready + 2 clean passes from 2 families)--> confirm pending
      --(fresh holdout, first try right, no hint)--> proven
  proven: FSRS card due -> review question; a fail -> at_risk -> one fresh confirm; fail again -> lapsed
          (back to practising, mastery score restarted, card kept).

Practice questions come from the opener (pooled LKT) until the IRT switch holds for this skill:
  the nightly evidence gate allows IRT (its held-out log loss is at least as good as LKT's), and
  belief variance <= 0.50, >= 4 clean answers on calibrated items, >= 3 fresh calibrated items left.
Both models predict and learn on every answer, so the switch needs no catch-up, and the gate has paired evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .behavior import rapid_guess
from .config import LoopConfig
from .items import ItemConfig, guess_floor, to_b
from .mastery import MasteryScore, Signal
from .models import LearnerGlobal, SkillModel, irt_weight
from .reviews import GOOD, Card, on_review, on_review_confirm
from .stuck import is_stuck

PRACTICE, REVIEW, CONFIRM, REVIEW_CONFIRM = "practice", "review", "confirm", "review_confirm"


# ------------------------------------------------------------------------------------------------ inputs
@dataclass(frozen=True)
class Item:
    id: str
    skill_id: str
    family: str
    format: str  # mcq | msq | numeric | open ...
    n_options: int | None
    difficulty: float | None  # authored 1..10
    split: str = "practice"  # practice | holdout (holdout items are only used to confirm)
    expected_ms: float | None = None


@dataclass(frozen=True)
class AnswerEvent:
    event_id: str
    learner_id: str
    skill_id: str
    item_id: str
    at: datetime
    mode: str  # what the engine asked for: practice | review | confirm | review_confirm
    first_correct: bool | None
    final_correct: bool | None
    attempts: int = 1
    hints_before_first: int = 0
    hint_kinds: tuple[str, ...] = ()
    revealed: bool = False
    active_ms: int | None = None


@dataclass
class ItemParams:
    b: float
    var: float
    n: int
    calibrated: bool


@dataclass
class Versions:
    """Pinned for one engine instance; every log row records them so a replay is exact."""

    items: dict[str, ItemParams]
    item_version: int
    fsrs_weights: tuple[float, ...]
    fsrs_version: int
    lkt_weights: tuple[float, ...]
    lkt_version: int
    irt_allowed: bool
    gate_version: int


# ------------------------------------------------------------------------------------------------ state
@dataclass
class SkillState:
    learner_id: str
    skill_id: str
    status: str = "new"  # new | practising | proven
    retention: str | None = None  # retained | at_risk (only while proven)
    pending: str | None = None  # confirm | review_confirm: the next question must be a fresh holdout item
    stage: str = "lkt"  # lkt | irt: who picks practice questions
    model: SkillModel = field(default_factory=SkillModel)
    mastery: dict | None = None
    card: list = field(default_factory=list)  # FSRS history [(iso, grade)]
    seen: dict = field(default_factory=dict)  # item id -> times shown
    clean_calibrated: int = 0
    lapses: int = 0
    proven_at: str | None = None
    last_at: str | None = None
    recent: list = field(default_factory=list)  # (first_try_right, score after), last stuck_window+1 this episode
    episode_attempts: int = 0  # practice answers with a first try this episode (no episode counter existed before)
    stuck: bool = False  # wheel-spinning: see stuck.is_stuck

    def score(self) -> MasteryScore:
        return MasteryScore.from_dict(self.mastery) if self.mastery else MasteryScore()


@dataclass
class Decision:
    item_id: str | None
    mode: str
    model: str  # lkt | irt | none
    p: float | None
    reason: str


# ------------------------------------------------------------------------------------------------ helpers
def item_b(item: Item, v: Versions, icfg: ItemConfig) -> float:
    ip = v.items.get(item.id)
    return ip.b if ip is not None else to_b(item.difficulty, icfg)


def item_c(item: Item, icfg: ItemConfig) -> float:
    return guess_floor(item.format, item.n_options, icfg)


def calibrated(item: Item, v: Versions) -> bool:
    ip = v.items.get(item.id)
    return bool(ip and ip.calibrated)


def predict(st: SkillState, g: LearnerGlobal, item: Item, v: Versions, icfg: ItemConfig, cfg: LoopConfig):
    """(p_lkt, p_irt) before the answer. IRT's belief starts at the learner prior if the skill is new."""
    b, c = item_b(item, v, icfg), item_c(item, icfg)
    m = st.model
    if not m.started:
        m = SkillModel(**m.to_dict())
        m.start(g, cfg)
    return m.p_lkt(g, b, c, v.lkt_weights), m.p_irt(b, c)


def card_due(st: SkillState, v: Versions, cfg: LoopConfig) -> datetime | None:
    return Card(st.card).due_at(v.fsrs_weights, cfg.desired_retention)


def review_due(due: datetime | None, now: datetime, cfg: LoopConfig) -> bool:
    """daily: reviews are checked once, at the start of the learner's day, so one due at 10:00 waits for tomorrow."""
    if due is None:
        return False
    if cfg.review_check == "daily":
        return due <= now.replace(hour=0, minute=0, second=0, microsecond=0)
    return due <= now


def irt_ready(st: SkillState, items: list[Item], v: Versions, cfg: LoopConfig) -> bool:
    fresh = sum(1 for it in items if it.split == "practice" and it.id not in st.seen and calibrated(it, v))
    return (v.irt_allowed and st.model.started and st.model.var <= cfg.irt_var_max
            and st.clean_calibrated >= cfg.irt_min_clean_calibrated and fresh >= cfg.irt_min_fresh_calibrated)


def _fresh_first(pool: list[Item], st: SkillState, allow_seen: bool) -> list[Item]:
    unseen = [it for it in pool if it.id not in st.seen]
    if unseen or not allow_seen:
        return unseen
    least = min(st.seen.get(it.id, 0) for it in pool) if pool else 0
    return [it for it in pool if st.seen.get(it.id, 0) == least]


def pick_review(practice: list[Item], holdout: list[Item], st: SkillState, g: LearnerGlobal, v: Versions,
                icfg: ItemConfig, cfg: LoopConfig, use_irt: bool):
    """A review tests memory, not the edge of ability: aim at review_target (0.90). Prefer, in order, a fresh item
    near the target, a least-shown item near it, then the closest of all. A 70%-target item fails 3 times in 10 even
    for a learner who remembers, and each fail is an FSRS Again that resets the interval and can start a lapse."""
    def p_of(it):
        p_l, p_i = predict(st, g, it, v, icfg, cfg)
        return p_i if use_irt else p_l

    scored = [(it, p_of(it)) for it in [*holdout, *practice]]
    if not scored:
        return None, None
    near = [s for s in scored if abs(s[1] - cfg.review_target) <= cfg.review_band]
    fresh = [s for s in near if s[0].id not in st.seen]
    pool = fresh or near or scored
    least = min(st.seen.get(s[0].id, 0) for s in pool)
    pool = [s for s in pool if st.seen.get(s[0].id, 0) == least]
    return min(pool, key=lambda s: (abs(s[1] - cfg.review_target), s[0].id))


def pick(cands: list[Item], st: SkillState, g: LearnerGlobal, v: Versions, icfg: ItemConfig, cfg: LoopConfig,
         use_irt: bool):
    """core_loop/picker.py: inside target +- band prefer the fewest-answered item (feeds calibration), else the
    closest to target. Ties: IRT information, lower difficulty, id."""
    scored = []
    for it in cands:
        p_l, p_i = predict(st, g, it, v, icfg, cfg)
        p = p_i if use_irt else p_l
        n = v.items[it.id].n if it.id in v.items else 0
        info = st.model.info(item_b(it, v, icfg), item_c(it, icfg)) if use_irt else 0.0
        scored.append((it, p, n, info))
    near = [s for s in scored if abs(s[1] - cfg.target) <= cfg.band] if cfg.band > 0 else []
    if near:
        best = min(near, key=lambda s: (s[2], abs(s[1] - cfg.target), s[0].id))
    else:
        best = min(scored, key=lambda s: (abs(s[1] - cfg.target), -s[3], s[0].difficulty or 0, s[0].id))
    return best[0], best[1]


# ------------------------------------------------------------------------------------------------ next question
def next_question(st: SkillState, g: LearnerGlobal, items: list[Item], v: Versions, now: datetime,
                  icfg: ItemConfig, cfg: LoopConfig) -> Decision:
    """What to ask next on this skill. Mutates st.stage only (the switch decision is part of state)."""
    practice = [it for it in items if it.split == "practice"]
    holdout = [it for it in items if it.split == "holdout"]

    def ask(pool: list[Item], mode: str, reason: str) -> Decision:
        it, p = pick(pool, st, g, v, icfg, cfg, use_irt=st.stage == "irt")
        return Decision(it.id, mode, st.stage, p, reason)

    fresh_holdout = [it for it in holdout if it.id not in st.seen]
    fresh_practice = [it for it in practice if it.id not in st.seen]

    if st.pending == REVIEW_CONFIRM:
        # core_loop/loop.py _holdout_item: a fresh holdout item, else the least-shown one (the check still runs)
        # holdout first (a question not drilled in practice), aimed at review_target like the review itself
        it, p = pick_review([], holdout, st, g, v, icfg, cfg, st.stage == "irt")
        if it is None:
            it, p = pick_review(practice, [], st, g, v, icfg, cfg, st.stage == "irt")
        if it is None:
            return Decision(None, REVIEW_CONFIRM, "none", None, "no question registered for this skill")
        return Decision(it.id, REVIEW_CONFIRM, st.stage, p, "review failed: one more check decides retained or lapsed")
    if st.status == "proven":
        due = card_due(st, v, cfg)
        if review_due(due, now, cfg):
            it, p = pick_review(practice, [], st, g, v, icfg, cfg, st.stage == "irt")  # holdout kept for checks
            if it is None:
                return Decision(None, REVIEW, "none", None, "no practice question registered for this skill")
            return Decision(it.id, REVIEW, st.stage, p, f"FSRS review due {due.isoformat()}")
        return Decision(None, REVIEW, "none", None,
                        f"proven; next review {due.isoformat() if due else 'not scheduled'}")
    if st.pending == CONFIRM:
        pool = fresh_holdout or fresh_practice  # certification needs a question this learner has never seen
        if pool:
            return ask(pool, CONFIRM, "mastery score ready: one fresh unaided question to certify")
        st.pending = None  # bank exhausted for this learner: keep practising; proof waits for new questions

    st.stage = "irt" if irt_ready(st, items, v, cfg) or (st.stage == "irt" and v.irt_allowed) else "lkt"
    pool = _fresh_first(practice, st, cfg.fresh_seen_ok)
    if not pool:
        return Decision(None, PRACTICE, "none", None, "no practice question left for this skill")
    it, p = pick(pool, st, g, v, icfg, cfg, use_irt=st.stage == "irt")
    reason = f"closest to {cfg.target:.0%} chance by {st.stage}"
    if st.stuck:
        reason += "; stuck: try a prerequisite or a worked example"
    return Decision(it.id, PRACTICE, st.stage, p, reason)


# ------------------------------------------------------------------------------------------------ record answer
def signal_for(e: AnswerEvent, item: Item, first_exposure: bool) -> Signal:
    return Signal(at=e.at, kind="confirm" if e.mode in (CONFIRM, REVIEW_CONFIRM) else "practice",
                  item_id=item.id, family=item.family, fmt=item.format, n_options=item.n_options,
                  difficulty=float(item.difficulty if item.difficulty is not None else 5.5),
                  first_correct=e.first_correct, final_correct=e.final_correct, attempts=e.attempts,
                  hints_before_first=e.hints_before_first, hint_kinds=tuple(e.hint_kinds), revealed=e.revealed,
                  active_ms=e.active_ms, expected_ms=item.expected_ms, first_exposure=first_exposure,
                  quiz_score=None)


def _clear_episode(st: SkillState) -> None:
    """Proof, lapse or leaving stuck: the stuck window and its attempt count start again."""
    st.recent, st.episode_attempts, st.stuck = [], 0, False


def apply_answer(st: SkillState, g: LearnerGlobal, item: Item, e: AnswerEvent, v: Versions, icfg: ItemConfig,
                 cfg: LoopConfig) -> dict:
    """Update every model for one answered question. Returns the log row (pre-answer predictions included)."""
    if item.skill_id != st.skill_id or e.skill_id != st.skill_id:
        raise ValueError(f"item {item.id} is not on skill {st.skill_id}")
    b, c = item_b(item, v, icfg), item_c(item, icfg)
    st.model.start(g, cfg)
    first_exposure = item.id not in st.seen
    y = 1 if e.first_correct else 0
    answered = e.first_correct is not None
    p_lkt, p_irt = st.model.p_lkt(g, b, c, v.lkt_weights), st.model.p_irt(b, c)
    x_lkt = st.model.lkt_features(g, b)
    theta_before, var_before, g_theta_before = st.model.theta, st.model.var, g.theta
    status_before, retention_before = st.status, st.retention
    # a rapid first try is a likely guess: it moves no learner model, no item calibration (S2 and FSRS still see it)
    rapid = answered and rapid_guess(e.active_ms, item.expected_ms, e.first_correct, c, cfg)
    clean = answered and bool(e.first_correct) and e.hints_before_first == 0 and not e.revealed and first_exposure
    clean = clean and not rapid
    calib_ok = answered and first_exposure and e.hints_before_first == 0 and not e.revealed and not rapid

    # learner models: first try only (both LKT and IRT, whichever is picking)
    if answered and not rapid:
        st.model.observe(y, irt_weight(e.hints_before_first, e.revealed, cfg), b, c, cfg)
        g.observe(y, b, c, cfg)
        if clean and calibrated(item, v):
            st.clean_calibrated += 1

    # FSRS card: the first answer on each new day is graded. card_starts=proof: only while proven (the card itself
    # starts at certification, below); first_answer: from the skill's first answer, practice included.
    slow = bool(e.active_ms and item.expected_ms and e.active_ms > cfg.slow_ratio * item.expected_ms)
    counts = answered and (cfg.card_starts == "first_answer" or st.status == "proven")
    fsrs_grade = Card(st.card).observe(e.at, bool(e.final_correct and e.first_correct),
                                       e.hints_before_first > 0 or e.revealed or slow) if counts else None
    if fsrs_grade is not None:
        st.card = st.card + [(e.at.isoformat(), fsrs_grade)]

    # mastery and status
    ms = st.score()
    sig = signal_for(e, item, first_exposure)
    certified = False
    if e.mode == PRACTICE:
        ms.update(sig)
        if st.status == "new":
            st.status = "practising"
        if st.status == "practising" and ms.wants_confirm():
            st.pending = CONFIRM
        if e.first_correct is not None and not rapid:  # a rapid guess is disengagement, not wheel-spinning
            st.recent = (st.recent + [(bool(e.first_correct), ms.score())])[-(cfg.stuck_window + 1):]
            st.episode_attempts += 1
            was_stuck = st.stuck
            st.stuck = is_stuck(st.recent, st.episode_attempts, cfg)
            if was_stuck and not st.stuck:
                _clear_episode(st)  # left stuck: the detector starts a fresh window
    elif e.mode == CONFIRM:
        certified = ms.on_confirm(sig)
        st.pending = None
        if certified:
            st.status, st.retention, st.proven_at = "proven", "retained", e.at.isoformat()
            _clear_episode(st)
            if cfg.card_starts == "proof" and Card(st.card).is_review(e.at):
                st.card = st.card + [(e.at.isoformat(), GOOD)]  # the proof is the card's first (or next) Good
        elif st.status == "practising" and ms.wants_confirm():
            st.pending = None  # a failed confirm sends the learner back to practice before another check
    elif e.mode == REVIEW:
        if st.status == "proven":
            st.retention = on_review(st.retention or "retained", bool(e.first_correct) and not e.revealed)
            if st.retention == "at_risk":
                st.pending = REVIEW_CONFIRM
    elif e.mode == REVIEW_CONFIRM:
        ok = bool(e.first_correct) and e.hints_before_first == 0 and not e.revealed
        st.retention = on_review_confirm(st.retention or "at_risk", ok)
        st.pending = None
        if st.retention == "lapsed":
            st.status, st.retention, st.lapses, st.proven_at = "practising", None, st.lapses + 1, None
            ms.reset()
            _clear_episode(st)
    else:
        raise ValueError(f"unknown mode {e.mode}")
    st.mastery = ms.to_dict()
    st.seen[item.id] = st.seen.get(item.id, 0) + 1
    st.last_at = e.at.isoformat()

    return {
        "event_id": e.event_id, "learner_id": e.learner_id, "skill_id": e.skill_id, "item_id": item.id,
        "at": e.at, "mode": e.mode, "stage": st.stage, "first_correct": e.first_correct,
        "final_correct": e.final_correct, "hints": e.hints_before_first, "revealed": e.revealed,
        "active_ms": e.active_ms, "first_exposure": first_exposure, "b": b, "c": c,
        "item_calibrated": calibrated(item, v), "p_lkt": p_lkt, "p_irt": p_irt, "x_lkt": x_lkt,
        "theta_before": theta_before, "var_before": var_before, "theta_after": st.model.theta,
        "var_after": st.model.var, "learner_theta_before": g_theta_before, "calib_ok": calib_ok, "rapid_guess": rapid,
        "mastery_score": ms.score(), "certified": certified, "fsrs_grade": fsrs_grade,
        "status_before": status_before, "status_after": st.status, "retention_before": retention_before,
        "retention_after": st.retention, "item_version": v.item_version, "fsrs_version": v.fsrs_version,
        "lkt_version": v.lkt_version, "gate_version": v.gate_version, "config": cfg.digest(),
    }


def view(st: SkillState, v: Versions, now: datetime, cfg: LoopConfig) -> dict:
    ms = st.score()
    due = card_due(st, v, cfg)
    return {"learner_id": st.learner_id, "skill_id": st.skill_id, "status": st.status, "retention": st.retention,
            "pending": st.pending, "stage": st.stage, "mastery_score": round(ms.score(), 4),
            "mastery_bar": ms.to_dict()["params"]["bar"], "wants_confirm": ms.wants_confirm(),
            "theta": st.model.theta, "var": st.model.var, "answers": st.model.n,
            "review_due_at": due.isoformat() if due else None,
            "review_due_now": bool(st.status == "proven" and review_due(due, now, cfg)),
            "recall_now": Card(st.card).recall(now, v.fsrs_weights), "lapses": st.lapses, "proven_at": st.proven_at,
            "stuck": st.stuck, "last_at": st.last_at}
