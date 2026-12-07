"""The core loop's decisions, as pure functions over plain state. No database here: engine.py loads and saves.

One (learner, skill) moves through:
  new -> practising --(S2 ready + 2 clean passes from 2 families)--> confirm pending
      --(fresh holdout, first try right, no hint)--> proven
  proven: FSRS card due -> review question; a fail -> at_risk -> one fresh confirm; fail again -> lapsed
          (back to practising, mastery score restarted, card kept).

Every question is picked by one model, from a skill's first answer: 1PL IRT with a learner prior (models.py). It
predicts the chance of a first-try right answer from the learner's ability on the skill and the question's
difficulty, which the nightly batch calibrates. There is no LKT opener and no LKT -> IRT switch (IRT_REPORT.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .behavior import rapid_guess
from .config import LoopConfig
from .items import ItemConfig, guess_floor, to_b
from .mastery import MasteryScore, Signal
from .mastery_b1pl import B1PLMastery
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
    answer_changed: bool = False  # changed the chosen answer before submitting
    timed: bool = False  # answered inside a timed, mock or mixed set (Advanced proven needs one hard timed pass)
    resources_before: int | None = None  # lessons opened on the skill since the last answer; None = engine counts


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


# ------------------------------------------------------------------------------------------------ state
@dataclass
class SkillState:
    learner_id: str
    skill_id: str
    status: str = "new"  # new | practising | proven
    retention: str | None = None  # retained | at_risk (only while proven)
    pending: str | None = None  # confirm | review_confirm: the next question must be a fresh holdout item
    stage: str = "irt"  # the model that picks questions; always irt (the column stays for old rows that say lkt)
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

    def score(self) -> MasteryScore | B1PLMastery:
        """The stored mastery state, in the engine it was made with; a skill with no answers gets B1PL."""
        return mastery_from(self.mastery)


def mastery_from(d: dict | None, engine: str = "b1pl") -> MasteryScore | B1PLMastery:
    if d:
        return B1PLMastery.from_dict(d) if d.get("engine") == "b1pl" else MasteryScore.from_dict(d)
    return B1PLMastery() if engine == "b1pl" else MasteryScore()


def level_of(st: SkillState, ms) -> str | None:
    """None (not proven) | proven | advanced."""
    if st.status != "proven":
        return None
    return "advanced" if getattr(ms, "advanced_at", None) else "proven"


@dataclass
class Decision:
    item_id: str | None
    mode: str
    model: str  # irt | none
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


def predict(st: SkillState, g: LearnerGlobal, item: Item, v: Versions, icfg: ItemConfig, cfg: LoopConfig) -> float:
    """IRT's chance of a first-try right answer. The belief starts at the learner prior if the skill is new."""
    return _belief(st, g, cfg).p_irt(item_b(item, v, icfg), item_c(item, icfg))


def _belief(st: SkillState, g: LearnerGlobal, cfg: LoopConfig) -> SkillModel:
    """The skill's IRT belief; for a skill not started yet, a copy started at the learner prior (st is not changed)."""
    m = st.model
    if not m.started:
        m = SkillModel(**m.to_dict())
        m.start(g, cfg)
    return m


def card_due(st: SkillState, v: Versions, cfg: LoopConfig) -> datetime | None:
    return Card(st.card).due_at(v.fsrs_weights, cfg.desired_retention)


def review_due(due: datetime | None, now: datetime, cfg: LoopConfig) -> bool:
    """daily: reviews are checked once, at the start of the learner's day, so one due at 10:00 waits for tomorrow."""
    if due is None:
        return False
    if cfg.review_check == "daily":
        return due <= now.replace(hour=0, minute=0, second=0, microsecond=0)
    return due <= now


def _fresh_first(pool: list[Item], st: SkillState, allow_seen: bool) -> list[Item]:
    unseen = [it for it in pool if it.id not in st.seen]
    if unseen or not allow_seen:
        return unseen
    least = min(st.seen.get(it.id, 0) for it in pool) if pool else 0
    return [it for it in pool if st.seen.get(it.id, 0) == least]


def pick_review(practice: list[Item], holdout: list[Item], st: SkillState, g: LearnerGlobal, v: Versions,
                icfg: ItemConfig, cfg: LoopConfig):
    """A review tests memory, not the edge of ability: aim at review_target (0.90). Prefer, in order, a fresh item
    near the target, a least-shown item near it, then the closest of all. A 70%-target item fails 3 times in 10 even
    for a learner who remembers, and each fail is an FSRS Again that resets the interval and can start a lapse."""
    scored = [(it, predict(st, g, it, v, icfg, cfg)) for it in [*holdout, *practice]]
    if not scored:
        return None, None
    near = [s for s in scored if abs(s[1] - cfg.review_target) <= cfg.review_band]
    fresh = [s for s in near if s[0].id not in st.seen]
    pool = fresh or near or scored
    least = min(st.seen.get(s[0].id, 0) for s in pool)
    pool = [s for s in pool if st.seen.get(s[0].id, 0) == least]
    return min(pool, key=lambda s: (abs(s[1] - cfg.review_target), s[0].id))


def pick(cands: list[Item], st: SkillState, g: LearnerGlobal, v: Versions, icfg: ItemConfig, cfg: LoopConfig):
    """core_loop/picker.py: inside target +- band prefer the fewest-answered item (feeds calibration), else the
    closest to target. Ties: IRT information, lower difficulty, id."""
    m = _belief(st, g, cfg)
    scored = []
    for it in cands:
        b, c = item_b(it, v, icfg), item_c(it, icfg)
        n = v.items[it.id].n if it.id in v.items else 0
        scored.append((it, m.p_irt(b, c), n, m.info(b, c)))
    near = [s for s in scored if abs(s[1] - cfg.target) <= cfg.band] if cfg.band > 0 else []
    if near:
        best = min(near, key=lambda s: (s[2], abs(s[1] - cfg.target), s[0].id))
    else:
        best = min(scored, key=lambda s: (abs(s[1] - cfg.target), -s[3], s[0].difficulty or 0, s[0].id))
    return best[0], best[1]


# ------------------------------------------------------------------------------------------------ next question
def next_question(st: SkillState, g: LearnerGlobal, items: list[Item], v: Versions, now: datetime,
                  icfg: ItemConfig, cfg: LoopConfig) -> Decision:
    """What to ask next on this skill. Mutates st.pending only (when the bank has no fresh question to confirm on)."""
    practice = [it for it in items if it.split == "practice"]
    holdout = [it for it in items if it.split == "holdout"]

    def ask(pool: list[Item], mode: str, reason: str) -> Decision:
        it, p = pick(pool, st, g, v, icfg, cfg)
        return Decision(it.id, mode, "irt", p, reason)

    fresh_holdout = [it for it in holdout if it.id not in st.seen]
    fresh_practice = [it for it in practice if it.id not in st.seen]

    if st.pending == REVIEW_CONFIRM:
        # core_loop/loop.py _holdout_item: a fresh holdout item, else the least-shown one (the check still runs)
        # holdout first (a question not drilled in practice), aimed at review_target like the review itself
        it, p = pick_review([], holdout, st, g, v, icfg, cfg)
        if it is None:
            it, p = pick_review(practice, [], st, g, v, icfg, cfg)
        if it is None:
            return Decision(None, REVIEW_CONFIRM, "none", None, "no question registered for this skill")
        return Decision(it.id, REVIEW_CONFIRM, "irt", p, "review failed: one more check decides retained or lapsed")
    if st.status == "proven":
        due = card_due(st, v, cfg)
        if review_due(due, now, cfg):
            it, p = pick_review(practice, [], st, g, v, icfg, cfg)  # holdout kept for checks
            if it is None:
                return Decision(None, REVIEW, "none", None, "no practice question registered for this skill")
            return Decision(it.id, REVIEW, "irt", p, f"FSRS review due {due.isoformat()}")
        return Decision(None, REVIEW, "none", None,
                        f"proven; next review {due.isoformat() if due else 'not scheduled'}")
    if st.pending == CONFIRM:
        pool = fresh_holdout or fresh_practice  # certification needs a question this learner has never seen
        if pool:
            return ask(pool, CONFIRM, "mastery score ready: one fresh unaided question to certify")
        st.pending = None  # bank exhausted for this learner: keep practising; proof waits for new questions

    st.stage = "irt"
    pool = _fresh_first(practice, st, cfg.fresh_seen_ok)
    if not pool:
        return Decision(None, PRACTICE, "none", None, "no practice question left for this skill")
    it, p = pick(pool, st, g, v, icfg, cfg)
    reason = f"closest to {cfg.target:.0%} chance by irt"
    if st.stuck:
        reason += "; stuck: try a prerequisite or a worked example"
    return Decision(it.id, PRACTICE, "irt", p, reason)


# ------------------------------------------------------------------------------------------------ record answer
def skill_band(items: list[Item], v: Versions, icfg: ItemConfig) -> tuple[float | None, float | None]:
    """(typical b, hard band) of a skill: median and 2/3 quantile of its bank's b."""
    bs = sorted(item_b(it, v, icfg) for it in items)
    if not bs:
        return None, None
    q = lambda f: bs[min(len(bs) - 1, int(f * (len(bs) - 1) + 0.5))]  # noqa: E731
    return q(0.5), q(2 / 3)


def signal_for(e: AnswerEvent, item: Item, first_exposure: bool, *, b: float | None = None, c: float = 0.0,
               band: tuple[float | None, float | None] = (None, None),
               long_formats: tuple[str, ...] = ()) -> Signal:
    return Signal(at=e.at, kind="confirm" if e.mode in (CONFIRM, REVIEW_CONFIRM) else "practice",
                  item_id=item.id, family=item.family, fmt=item.format, n_options=item.n_options,
                  difficulty=float(item.difficulty if item.difficulty is not None else 5.5),
                  first_correct=e.first_correct, final_correct=e.final_correct, attempts=e.attempts,
                  hints_before_first=e.hints_before_first, hint_kinds=tuple(e.hint_kinds), revealed=e.revealed,
                  active_ms=e.active_ms, expected_ms=item.expected_ms, first_exposure=first_exposure,
                  quiz_score=None, b=b, c=c, b_ref=band[0], b_hard=band[1],
                  resources_before=e.resources_before or 0, answer_changed=e.answer_changed, timed=e.timed,
                  long_answer=item.format in long_formats)


def _clear_episode(st: SkillState) -> None:
    """Proof, lapse or leaving stuck: the stuck window and its attempt count start again."""
    st.recent, st.episode_attempts, st.stuck = [], 0, False


def apply_answer(st: SkillState, g: LearnerGlobal, item: Item, e: AnswerEvent, v: Versions, icfg: ItemConfig,
                 cfg: LoopConfig, skill_items: list[Item] | None = None) -> dict:
    """Update every model for one answered question. Returns the log row (pre-answer predictions included).
    skill_items: the skill's bank, for B1PL's typical and hard difficulty (None keeps the last ones stored)."""
    if item.skill_id != st.skill_id or e.skill_id != st.skill_id:
        raise ValueError(f"item {item.id} is not on skill {st.skill_id}")
    b, c = item_b(item, v, icfg), item_c(item, icfg)
    st.model.start(g, cfg)
    first_exposure = item.id not in st.seen
    y = 1 if e.first_correct else 0
    answered = e.first_correct is not None
    p_irt = st.model.p_irt(b, c)
    theta_before, var_before, g_theta_before = st.model.theta, st.model.var, g.theta
    status_before, retention_before = st.status, st.retention
    # a rapid first try is a likely guess: it moves no learner model, no item calibration (S2 and FSRS still see it)
    rapid = answered and rapid_guess(e.active_ms, item.expected_ms, e.first_correct, c, cfg)
    clean = answered and bool(e.first_correct) and e.hints_before_first == 0 and not e.revealed and first_exposure
    clean = clean and not rapid
    calib_ok = answered and first_exposure and e.hints_before_first == 0 and not e.revealed and not rapid

    # learner model (IRT belief and the learner prior): first try only
    if answered and not rapid:
        st.model.observe(y, irt_weight(e.hints_before_first, e.revealed, cfg), b, c, cfg)
        g.observe(y, b, c, cfg)
        if clean and calibrated(item, v):
            st.clean_calibrated += 1

    # FSRS-7 card: every answer is graded, same-day ones included. card_starts=proof: only while proven (the card
    # itself starts at certification, below); first_answer: from the skill's first answer, practice included.
    slow = bool(e.active_ms and item.expected_ms and e.active_ms > cfg.slow_ratio * item.expected_ms)
    counts = answered and (cfg.card_starts == "first_answer" or st.status == "proven")
    fsrs_grade = Card(st.card).observe(e.at, bool(e.final_correct and e.first_correct),
                                       e.hints_before_first > 0 or e.revealed or slow) if counts else None
    if fsrs_grade is not None:
        st.card = st.card + [(e.at.isoformat(), fsrs_grade)]

    # mastery and status
    ms = mastery_from(st.mastery, cfg.mastery_engine)
    b1pl = isinstance(ms, B1PLMastery)
    band = skill_band(skill_items, v, icfg) if skill_items else (None, None)
    sig = signal_for(e, item, first_exposure, b=b, c=c, band=band, long_formats=cfg.long_formats)
    level_before = level_of(st, ms)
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
            if cfg.card_starts == "proof":
                st.card = st.card + [(e.at.isoformat(), GOOD)]  # the proof is the card's first (or next) Good
        elif st.status == "practising" and ms.wants_confirm():
            st.pending = None  # a failed confirm sends the learner back to practice before another check
    elif e.mode == REVIEW:
        if b1pl:
            ms.update(sig)  # B1PL keeps learning after the proof (Advanced proven needs hard and timed passes)
        if st.status == "proven":
            st.retention = on_review(st.retention or "retained", bool(e.first_correct) and not e.revealed)
            if st.retention == "at_risk":
                st.pending = REVIEW_CONFIRM
    elif e.mode == REVIEW_CONFIRM:
        if b1pl:
            ms.update(sig)
        ok = bool(e.first_correct) and e.hints_before_first == 0 and not e.revealed
        st.retention = on_review_confirm(st.retention or "at_risk", ok)
        st.pending = None
        if st.retention == "lapsed":
            st.status, st.retention, st.lapses, st.proven_at = "practising", None, st.lapses + 1, None
            ms.reset()
            _clear_episode(st)
    else:
        raise ValueError(f"unknown mode {e.mode}")
    if b1pl and st.status == "proven" and not ms.advanced_at and ms.advanced_ready():
        ms.mark_advanced(e.at)
    st.mastery = ms.to_dict()
    st.seen[item.id] = st.seen.get(item.id, 0) + 1
    st.last_at = e.at.isoformat()

    return {
        "event_id": e.event_id, "learner_id": e.learner_id, "skill_id": e.skill_id, "item_id": item.id,
        "at": e.at, "mode": e.mode, "stage": st.stage, "first_correct": e.first_correct,
        "final_correct": e.final_correct, "hints": e.hints_before_first, "revealed": e.revealed,
        "active_ms": e.active_ms, "first_exposure": first_exposure, "b": b, "c": c,
        "item_calibrated": calibrated(item, v), "p_irt": p_irt,
        "theta_before": theta_before, "var_before": var_before, "theta_after": st.model.theta,
        "var_after": st.model.var, "learner_theta_before": g_theta_before, "calib_ok": calib_ok, "rapid_guess": rapid,
        "mastery_score": ms.score(), "certified": certified, "fsrs_grade": fsrs_grade,
        "mastery_engine": "b1pl" if b1pl else "s2", "level_before": level_before, "level_after": level_of(st, ms),
        "advanced_score": ms.advanced_score() if b1pl else None, "answer_changed": e.answer_changed,
        "timed": e.timed, "resources_before": e.resources_before or 0,
        "status_before": status_before, "status_after": st.status, "retention_before": retention_before,
        "retention_after": st.retention, "item_version": v.item_version, "fsrs_version": v.fsrs_version,
        "config": cfg.digest(),
    }


def view(st: SkillState, v: Versions, now: datetime, cfg: LoopConfig) -> dict:
    ms = st.score()
    due = card_due(st, v, cfg)
    return {"learner_id": st.learner_id, "skill_id": st.skill_id, "status": st.status, "retention": st.retention,
            "pending": st.pending, "stage": st.stage, "mastery_score": round(ms.score(), 4),
            "mastery_bar": ms.to_dict()["params"]["bar"], "wants_confirm": ms.wants_confirm(),
            "mastery_engine": getattr(ms, "engine", "s2"), "level": level_of(st, ms),
            "advanced_at": getattr(ms, "advanced_at", None),
            "advanced_score": round(ms.advanced_score(), 4) if isinstance(ms, B1PLMastery)
            and ms.advanced_score() is not None else None,
            "theta": st.model.theta, "var": st.model.var, "answers": st.model.n,
            "review_due_at": due.isoformat() if due else None,
            "review_due_now": bool(st.status == "proven" and review_due(due, now, cfg)),
            "recall_now": Card(st.card).recall(now, v.fsrs_weights), "lapses": st.lapses, "proven_at": st.proven_at,
            "stuck": st.stuck, "last_at": st.last_at}
