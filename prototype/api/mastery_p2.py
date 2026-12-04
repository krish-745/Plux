"""P1_BELIEF=p2: tech-2's prototype 2 (experiments/prototype_2, 5.1 at 967ccc89) drives mastery, Proven and review dates.

The app keeps prototype 1's loop (planner, triggers, T3 holds, re-plans) and its SQLite evidence log, which stays the
only record. Every belief change already goes through one function, `Store._apply(prev, event)`, for live answers and
for every rebuild (replay, held answers, admin score edits, time-machine copies). In p2 mode `P1Store` sends that
call here:

1. prototype 1's own update runs first, so the counters its triggers read (assessments_taken, run, ever_run,
   consecutive_misses, last_y_eff) move exactly as before;
2. prototype 2's `Core.step` runs on this topic's p2 state (kept on the topic as `SkillKTState.p2`), as a pure
   function: the graph and question difficulties come from Postgres, nothing is written;
3. the fields the app and the planner read are overwritten from prototype 2's view (`_fill`).

Because the p2 state travels inside the SQLite state, reset, copy, drop and replay need nothing new. Only answers on a
question move p2; module completions and other events without a question leave it as it was.

Not here (later phases): the nightly calibrate / tune / prior_fit jobs, and prototype 2's onboarding (starting guess
and diagnostic). Until then a topic never answered keeps prototype 1's prior for planning.
"""

from __future__ import annotations

import math
import os
import threading
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta

from experiments.prototype_1_3 import settings as p1_settings
from experiments.prototype_1_3.schemas import EvidenceEvent, SkillKTState, StudentProfile
from experiments.prototype_2 import evidence, item_params, store
from experiments.prototype_2.engine import Core, StudentContext, View, item_bank
from experiments.prototype_2.mastery import DUE, PROVEN, SkillState
from experiments.prototype_2.mastery import status_at as mastery_status_at
from experiments.prototype_2.memory import Fsrs, MemoryState
from prototype.api import kg_read

# The engine counts time in days from 0. Prototype 2 needs real, timezone-aware times: day 0 is this fixed moment.
EPOCH = datetime(2026, 7, 1, tzinfo=UTC)
SCALE = 1.0  # the per-student FSRS scale is the tuner's job (Phase 3); 1.0 until then
LOGIT_CAP = 6.0
FLOOR = 0.30  # experiments/prototype_1_3/kt_variants.py Config.floor (V7): the mean an idle topic fades toward
LADDER_DAYS = (1, 3, 7, 14, 30, 60, 120)


def log_id(e: EvidenceEvent) -> str:
    """The engine's event ids restart after a reset; the time keeps a new answer from looking like a logged one."""
    return f"{e.student_id}:{e.event_id}:{e.timestamp_days:.4f}"


def at_day(days: float) -> datetime:
    return EPOCH + timedelta(days=float(days))


def day_of(t: datetime) -> float:
    return (t - EPOCH).total_seconds() / 86400.0


# ---------------------------------------------------------------------------------------- p2 state <-> dict


def to_dict(s: SkillState) -> dict:
    d = asdict(s)
    for k in ("due_at", "updated_at"):
        d[k] = d[k].isoformat() if d[k] else None
    if s.memory is not None:
        d["memory"] = {"s": s.memory.s, "d": s.memory.d, "last_review_at": s.memory.last_review_at.isoformat()}
    d["passed_items"] = list(s.passed_items)
    return d


def from_dict(d: dict) -> SkillState:
    d = dict(d)
    d.pop("ladder_rung", None)  # adapter metadata, not part of prototype 2's state
    for k in ("due_at", "updated_at"):
        d[k] = datetime.fromisoformat(d[k]) if d.get(k) else None
    m = d.get("memory")
    d["memory"] = MemoryState(m["s"], m["d"], datetime.fromisoformat(m["last_review_at"])) if m else None
    d["passed_items"] = tuple(d.get("passed_items") or ())
    return SkillState(**d)


# ---------------------------------------------------------------------------------------- the bridge


class Bridge:
    """One prototype 2 `Core` per process, over the app's Postgres. Callers hold World.lock, so the one connection
    is never used by two threads at once; a separate lock guards building it."""

    def __init__(self, database_url: str):
        import psycopg

        self.conn = psycopg.connect(database_url, autocommit=True)
        store.migrate(self.conn)  # the additive p2_* tables (experiments/prototype_2/schema.sql)
        self.config_version, self.cfg = store.active_config(self.conn)
        self.fsrs_version, weights = store.active_fsrs(self.conn)
        store.seed_items(self.conn, self.cfg)
        self.item_version = store.active_items(self.conn)
        self.kg = store.KG(self.conn)
        self.items = item_bank(self.conn, self.kg, self.item_version, self.cfg, True)
        self.core = Core(self.kg, self.cfg, weights, self.items)
        self.fsrs = Fsrs(weights, SCALE)
        self._last: dict[str, tuple[str, list[dict]]] = {}  # sid -> the rows of the answer applied last (for log())

    # -- inputs ----------------------------------------------------------------------------------------------------
    def _item(self, qid: str) -> item_params.ItemParams:
        """The question's (a, b, c). A question the graph doesn't hold (a generated one) is a typical question."""
        try:
            diff, fmt, n_opt = self.kg.question(qid)
            b = self.items.b(qid)
        except KeyError:
            diff, fmt, n_opt, b = None, None, None, item_params.to_b(None, self.cfg)
        return replace(item_params.item_params(qid, diff, fmt, n_opt, self.cfg), b=b)

    def _known(self, qid: str) -> bool:
        try:
            self.kg.question(qid)
            return True
        except KeyError:
            return False

    def _context(self, profile: StudentProfile | None, others: dict[str, SkillKTState]) -> StudentContext:
        tested = {k: from_dict(s.p2) for k, s in others.items() if s.p2}
        facts = facts_of(profile)
        return StudentContext(facts, tested.get, lambda: tested, [])

    # -- one answer ------------------------------------------------------------------------------------------------
    def apply(self, prev: SkillKTState, p1_new: SkillKTState, e: EvidenceEvent, profile: StudentProfile | None,
              others: dict[str, SkillKTState]) -> SkillKTState:
        """`prev` before the event, `p1_new` after prototype 1's own update; returns `p1_new` with prototype 2's
        numbers. `others`: the student's other topic states as of this event (for the starting guess)."""
        if not e.item_id or e.signal_type == "module_completion":
            return self._fill(p1_new.model_copy(update={"p2": prev.p2}), at_day(e.timestamp_days))
        skill = self.kg.canonical(e.node_id)
        at = at_day(e.timestamp_days)
        s = from_dict(prev.p2) if prev.p2 else None
        if s is None:
            s = self.core.new_state(e.student_id, skill, at, self._context(profile, others), self.fsrs)
        if s.updated_at is not None and at < s.updated_at:
            at = s.updated_at  # an admin edit replays in log order; time never runs backwards for a topic
        qid = kg_read.question_id(e.item_id)
        answer = evidence.AnswerEvent(  # the app sends attempts = 1 + hints (main.submit): hints, never a retry
            event_id=str(e.event_id), student_id=e.student_id, question_id=qid,
            correct=e.raw_score / 100.0 >= p1_settings.PASS_AT, at=at, hints=max(0, e.attempts - 1),
            time_spent_s=e.time_spent_mins * 60.0 if e.time_spent_mins > 0 else None,
            expected_time_s=e.expected_time_mins * 60.0 if e.expected_time_mins > 0 else None)
        new, rows = s, []
        known = self._known(qid)  # the calibration job can only learn questions the graph holds
        for o in evidence.from_answer(answer, self._item(qid), {skill: 1.0}, self.cfg):  # this topic only
            before = new
            obs = card09(o, new, answer.hints)
            new, row = self.core.step(new, obs, at, True, self.fsrs)
            rung = int((prev.p2 or {}).get("ladder_rung", 0))
            new, rung = ladder_step(before, new, at, bool(obs.passed), rung, counted=obs.w > 0)
            row["due_after"] = new.due_at
            row.update(event_id=log_id(e), student_id=e.student_id, at=at, kind=answer.kind, event=answer.to_json(),
                       fsrs_scale=SCALE, item_version=self.item_version, context=answer.context,
                       config_version=self.config_version, fsrs_version=self.fsrs_version)
            if known:
                rows.append(row)
        self._last[e.student_id] = (log_id(e), rows)
        if new.status == PROVEN:
            back = False
        elif mastery_status_at(s, at) == DUE and new.status != PROVEN:
            back = True  # a due review that didn't hold
        else:
            back = prev.back_from_review
        payload = to_dict(new)
        payload["ladder_rung"] = rung
        return self._fill(p1_new.model_copy(update={"p2": payload, "back_from_review": back}), at)

    def log(self, e: EvidenceEvent) -> int:
        """Write the live answer just applied to p2_answer_log, the log the nightly jobs learn from (Phase 3).
        Replays never log, and neither do throwaway time-machine copies (ids with '~'). Safe to call twice."""
        last = self._last.pop(e.student_id, None)
        if last is None or last[0] != log_id(e) or "~" in e.student_id or not last[1]:
            return 0
        if store.event_logged(self.conn, last[0]):
            return 0
        with self.conn.transaction():
            store.ensure_student(self.conn, e.student_id)
            for row in last[1]:
                store.append_log(self.conn, row)
        return len(last[1])

    def forget_all(self) -> None:
        """A World reset starts every timeline again from day 0. The old answers would replay out of time order in
        the nightly jobs (prototype 2 refuses that), so every student's p2 rows go too. Learned versions stay."""
        self._last.clear()
        self.conn.execute("DELETE FROM p2_student")

    def view(self, s: SkillKTState, now: datetime) -> View | None:
        return self.core.view(from_dict(s.p2), now, SCALE) if s.p2 else None

    def project(self, s: SkillKTState, now_days: float) -> SkillKTState:
        """The topic as of the planner's clock: recall fades, a proven topic past its date is due."""
        return self._fill(s, at_day(now_days)) if s.p2 else s

    def _fill(self, s: SkillKTState, now: datetime) -> SkillKTState:
        v = self.view(s, now)
        if v is None:
            return s
        m = min(max(v.mastery, 1e-6), 1 - 1e-6)
        due = day_of(v.due_at) if v.due_at else None
        return s.model_copy(update={
            "proficiency_demonstrated": v.status in (PROVEN, DUE),
            "next_review_day": due if v.status in (PROVEN, DUE) else None,
            "p_mastery": v.mastery,
            "predicted_mean": faded(v.mastery, v.recall),
            "lcb_25": v.cautious,
            "elo_theta": max(-LOGIT_CAP, min(LOGIT_CAP, math.log(m / (1 - m)))),
            "passed_items": list(v.passed_items),
        })


def card09(o, s: SkillState, hints: int):
    """CARD-09 on top of prototype 2's evidence (decided 2026-12-02): proof needs strong, unhinted passes on
    different questions. A hinted answer still moves ability (prototype 2's 0.7 per hint) but never counts as a pass
    toward proof. Soft repeats are the default; strict zero-weight repeats remain available via the switch."""
    parts = {p.strip() for p in os.environ.get("P2_CARD09", "hints,soft_repeats").split(",")}
    if "repeats" in parts and o.question_id and o.question_id in s.passed_items:
        return replace(o, w=0.0, passed=False, memory_event=False, note="repeat of a passed question")
    if "soft_repeats" in parts and o.question_id and o.question_id in s.passed_items:
        # Keep `passed`: a right repeat is still right (memory grade, due review). It can't add a new distinct
        # question toward proof, because passed_items holds distinct ids; it only moves ability at a fifth.
        return replace(o, w=o.w * 0.2,
                       note=(o.note + "; " if o.note else "") + "repeat of a passed question (soft)")
    if "hints" in parts and hints > 0 and o.passed:
        return replace(o, passed=False, note=(o.note + "; " if o.note else "") + "hinted: not a proof pass")
    return o


def ladder_step(before: SkillState, after: SkillState, at: datetime, passed: bool, rung: int = 0,
                counted: bool = True) -> tuple[SkillState, int]:
    """Apply D017's fixed review ladder while FSRS remains shadow memory."""
    rung = min(max(int(rung), 0), len(LADDER_DAYS) - 1)
    if not counted:
        return replace(after, due_at=before.due_at), rung
    was_due = mastery_status_at(before, at) == DUE
    if before.status == PROVEN and was_due:
        rung = min(rung + 1, len(LADDER_DAYS) - 1) if passed else max(rung - 2, 0)
    if after.status != PROVEN:
        return replace(after, due_at=None), rung
    if before.status != PROVEN:
        rung = 0
    if before.status != PROVEN or was_due:
        return replace(after, due_at=at + timedelta(days=LADDER_DAYS[rung])), rung
    return replace(after, due_at=before.due_at), rung


def faded(mastery: float, recall: float) -> float:
    """The strength bar's number (strength.py reads predicted_mean). Prototype 2's mastery is ability only: forgetting
    widens its uncertainty and lowers FSRS recall, but never moves the mean. The bar has to fade with idle days, so it
    falls toward the same retained floor the engine's own V7 uses, by recall. Planning keeps the plain mastery."""
    if mastery <= FLOOR:
        return mastery
    return FLOOR + (mastery - FLOOR) * recall


def facts_of(profile: StudentProfile | None) -> store.Facts:
    """Prototype 2's facts from the app's profile: course grades (finished before day 0), programme and semester.
    Self-declared levels become claims; they only pull the start when prototype 2's `claims_pull` is on."""
    if profile is None:
        return store.Facts()
    from experiments.prototype_2.prior import CourseGrade

    before = EPOCH - timedelta(days=1)
    grades = tuple(CourseGrade(c, float(g), before) for c, g in sorted(profile.completed_courses.items()))
    claims = {k: ("confident" if v >= 0.7 else "rusty" if v >= 0.3 else "never")
              for k, v in profile.self_declared_skills.items()}
    prof = store.Profile(programme=profile.programme, year=profile.year, semester=profile.current_semester,
                         hours_per_week=profile.weekly_hours_available)
    return store.Facts(grades=grades, profile=prof, claims=claims)


_bridge: Bridge | None = None
_lock = threading.Lock()


def reload() -> None:
    """A nightly job adopted a new version (question difficulties, FSRS weights, starting-guess settings): the next
    answer builds a fresh Core that reads it."""
    global _bridge
    with _lock:
        if _bridge is not None:
            _bridge.conn.close()
        _bridge = None


def bridge(database_url: str | None = None) -> Bridge:
    global _bridge
    with _lock:
        if _bridge is None:
            from prototype.api.config import get_p1_settings

            _bridge = Bridge(database_url or get_p1_settings().database_url)
        return _bridge
