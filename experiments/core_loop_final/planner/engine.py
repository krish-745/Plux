"""The state and mastery engine's entry points (ARCHITECTURE.md section 6).

    eng = Engine(store.connect())
    eng.on_event(AnswerEvent(...))       # one answer or one total score: updates state, writes the log, one transaction
    eng.read(student, skill, now)        # the state as of `now`, with forgetting worked in; writes nothing
    replay(conn, student)                # every state rebuilt from the log alone
    python -m experiments.core_loop_final.planner.calibrate   # nightly: new question difficulties from the day's answers

`Core` holds the per-event logic with no database access, so the live engine and the replay share it exactly.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

import psycopg

from experiments.core_loop_final.planner import belief, evidence, item_params, mastery, memory, prior, store
from experiments.core_loop_final.planner.config import Config
from experiments.core_loop_final.planner.evidence import AnswerEvent, Event, Observation
from experiments.core_loop_final.planner.mastery import PROVEN, SkillState
from experiments.core_loop_final.planner.memory import Fsrs

ENGINE_VERSION = "p2-state-0.2"


def utc(at: datetime) -> datetime:
    if at.tzinfo is None:
        raise ValueError("event times must be timezone-aware")
    return at.astimezone(UTC)


@dataclass(frozen=True)
class View:
    """What the screen and the planner read for one skill at one moment."""

    student_id: str
    skill_id: str
    status: str  # new, practising, proven or due
    theta: float
    var: float  # with forgetting worked in
    mastery: float  # chance of passing a typical question of the skill (no guessing)
    cautious: float  # the same at the lower edge of the 75% band: what Proven is judged on
    recall: float  # FSRS recall now (1.0 before the first answer)
    due_at: datetime | None
    n_answers: int
    passed_items: tuple[str, ...]
    prior_source: str
    state: SkillState

    @property
    def missed_items(self) -> tuple[str, ...]:
        """Distinct items missed since the last independent pass on this skill."""
        return self.state.missed_items


@dataclass
class StudentContext:
    """What Core may read about one student at one moment: the facts recorded by then, a state getter, every state
    before this event, and the onboarding answers logged before it, as (skill, y, weight, b, c)."""
    facts: store.Facts
    get_state: Callable[[str], SkillState | None]
    tested: Callable[[], dict[str, SkillState]]
    spread: list[tuple[str, float, float, float, float]]


def spread_rows(rows) -> list[tuple[str, float, float, float, float]]:
    """Counted onboarding answers as spreading sources (ONBOARDING.md 6.1)."""
    return [(r[0], float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in rows if r[3] > 0]


class Core:
    """Event -> new states and log rows. No database: the graph comes in as `kg` (store.KG or anything with the same
    methods), states through `get_state`."""

    def __init__(self, kg, cfg: Config, weights: tuple[float, ...], items: item_params.ItemBank):
        self.kg, self.cfg, self.weights, self.items = kg, cfg, weights, items
        self._b_ref: dict[str, float] = {}
        self._reach: dict[tuple[str, bool], dict[str, int]] = {}

    # -- inputs ------------------------------------------------------------------------------------------------
    def b_ref(self, skill: str) -> float:
        """The median difficulty of the skill's questions under the active question version (fixed per Core, so
        cached)."""
        if skill not in self._b_ref:
            b = self.items.b
            self._b_ref[skill] = item_params.b_ref([b(q) for q in self.kg.skill_questions(skill)],
                                                   [b(q) for q in self.kg.course_questions(skill)])
        return self._b_ref[skill]

    def observations(self, e: Event) -> list[Observation]:
        cfg = self.cfg
        if isinstance(e, AnswerEvent):
            diff, fmt, n_opt = self.kg.question(e.question_id)
            item = replace(item_params.item_params(e.question_id, diff, fmt, n_opt, cfg), b=self.items.b(e.question_id))
            return evidence.from_answer(e, item, self.kg.tags(e.question_id), cfg)
        skills: dict[str, float] = {}
        for s, share in e.skills.items():
            c = self.kg.canonical(s)
            skills[c] = skills.get(c, 0.0) + share
        e2 = replace(e, skills=skills)
        return evidence.from_aggregate(e2, {s: self.b_ref(s) for s in skills}, cfg.c_open, cfg)

    def _within(self, skill: str, up: bool) -> dict[str, int]:
        key = (skill, up)
        if key not in self._reach:
            self._reach[key] = self.kg.within(skill, self.cfg.spread_hops, up)
        return self._reach[key]

    def prior_inputs(self, skill: str, at: datetime, ctx: StudentContext) -> prior.Inputs:
        """Everything the starting guess of `skill` may use at `at` (ONBOARDING.md 4): grades and facts recorded by
        then,
        the student's other tested skills, and the onboarding answers logged before this event."""
        cfg, kg = self.cfg, self.kg
        taught = kg.courses(skill)
        mine = tuple(g for g in ctx.facts.grades if g.course_id in taught and g.completed_at <= at)
        graded = {g.course_id for g in ctx.facts.grades}
        prof = ctx.facts.profile
        passed: tuple[str, ...] = ()
        if prof.programme and prof.semester:
            passed = tuple(sorted(c for c, (sem, progs) in kg.core_courses().items()
                                  if c in taught and sem is not None and sem < prof.semester
                                  and prof.programme in progs and c not in prof.not_passed and c not in graded))
        tested = {k: s for k, s in ctx.tested().items() if s.n_answers > 0 and k != skill}

        def rel(k: str, s: SkillState) -> prior.Tested:
            return prior.Tested(k, s.theta - s.b_ref, s.var)

        pre = tuple(rel(k, tested[k]) for k in kg.prereqs(skill) if k in tested)
        spread, spread_from = [], set()
        for j, y, w, b, c in ctx.spread:
            if w <= 0 or j == skill:
                continue
            if y >= 0.5:
                h = self._within(j, True).get(skill)  # skill is a prerequisite of j
                rho = cfg.rho_spread_up
            else:
                h = self._within(j, False).get(skill)  # skill is built on j
                rho = cfg.rho_spread_down
            if h is None:
                continue
            spread.append(prior.Spread(j, y, w * rho * cfg.spread_fade ** (h - 1), b - self.b_ref(j), c))
            spread_from.add(j)
        used = {t.skill_id for t in pre} | spread_from
        others = [rel(k, s) for k, s in sorted(tested.items()) if k not in used]
        area = tuple(t for t in others if kg.courses(t.skill_id) & taught)
        claim = ctx.facts.claims.get(skill)
        if claim is None:
            claim = next((ctx.facts.claims[c] for c in sorted(taught) if c in ctx.facts.claims), None)
        return prior.Inputs(self.b_ref(skill), mine, passed, pre, tuple(spread), area, tuple(others), claim)

    def new_state(self, student: str, skill: str, at: datetime, ctx: StudentContext, fsrs: Fsrs) -> SkillState:
        """A skill's starting state: the starting guess and, when a finished course teaches it, the FSRS card that
        course started (ONBOARDING.md 4.5), so forgetting before the first answer is counted through FSRS only."""
        cfg = self.cfg
        if cfg.prior_mode == "legacy":
            taught = self.kg.courses(skill)
            mine = [g for g in ctx.facts.grades if g.course_id in taught and g.completed_at <= at]
            tested = ctx.tested()
            pre = [t.theta for p in self.kg.prereqs(skill) if (t := tested.get(p)) is not None and t.n_answers > 0]
            p = prior.legacy_initial(self.b_ref(skill), mine, pre, at, cfg)
            return SkillState(student, skill, p.theta, p.var, self.b_ref(skill), prior_source=p.source,
                              updated_at=at)
        x = self.prior_inputs(skill, at, ctx)
        p = prior.initial(x, cfg)
        mem = None
        card = prior.course_card(x.grades, cfg)
        if card is not None:
            m = fsrs.start(card[0], card[1])
            mem = replace(m, s=m.s * cfg.course_memory_mult)
        return SkillState(student, skill, p.theta, p.var, x.b_ref, memory=mem, prior_source=p.source, updated_at=at,
                          memory_from_course=cfg.attempt_evidence and mem is not None)

    # -- one observation ---------------------------------------------------------------------------------------
    def step(self, s: SkillState, o: Observation, at: datetime, single: bool, fsrs: Fsrs) -> tuple[SkillState, dict]:
        cfg = self.cfg
        rec = fsrs.recall_at(s.memory, at)
        v_eff = memory.var_eff(s.var, rec, cfg)
        upd = belief.update(s.theta, v_eff, o.y, o.w, o.a, o.b, o.c, cfg)
        counted = o.w > 0
        mem, review, g = s.memory, False, None
        from_course = s.memory_from_course or (s.memory is not None and s.n_answers == 0)
        new_session = o.session_id is None or o.session_id != s.review_session
        ready = s.follow_up_at is None or at >= s.follow_up_at
        if counted and o.memory_event and memory.is_review(s.memory, at) and (
            not cfg.attempt_evidence or (new_session and ready)
        ):
            g = memory.grade(o.passed, o.hinted_or_slow, o.fast, o.b, s.theta)
            mem = fsrs.start(g, at) if s.memory is None else fsrs.review(s.memory, g, at)
            review = True
        passed = s.passed_items
        if o.passed and o.question_id and o.question_id not in passed:
            passed = (*passed, o.question_id)
        follow_up, missed = s.follow_up_at, s.missed_items
        independent = o.memory_event if cfg.attempt_evidence else counted and single
        if cfg.attempt_evidence:
            if independent and o.question_id:
                if o.passed:
                    missed = ()
                elif o.question_id not in missed:
                    missed = (*missed, o.question_id)
            if review and o.passed:
                follow_up = None
            elif review and follow_up is not None and at >= follow_up:
                follow_up = at + timedelta(hours=cfg.assisted_follow_up_hours)
            if o.assisted_success:
                short = at + timedelta(hours=cfg.assisted_follow_up_hours)
                follow_up = min(date for date in (short, follow_up, s.due_at) if date is not None and date > at)
        after = replace(s, theta=upd.theta, var=upd.var, memory=mem, passed_items=passed,
                        follow_up_at=follow_up, missed_items=missed,
                        review_session=o.session_id if review or o.assisted_success else s.review_session,
                        memory_from_course=from_course and not review if cfg.attempt_evidence else False,
                        last_was_miss=(o.y < 0.5) if independent else s.last_was_miss,
                        n_answers=s.n_answers + (1 if counted else 0), updated_at=at)
        status, clear = mastery.next_status(
            s, after, at, review if cfg.attempt_evidence else single, o.passed, counted, upd.var, cfg,
            proof_eligible=not cfg.attempt_evidence or o.passed,
        )
        if clear:
            after = mastery.cleared(after)
        if status != PROVEN or mem is None:
            due = None
        elif s.status != PROVEN or review:
            due = fsrs.due_at(mem, cfg.desired_retention)
        else:
            due = s.due_at
        after = replace(after, status=status, due_at=due)
        row = {"skill_id": s.skill_id, "question_id": o.question_id, "y": o.y, "weight": o.w, "note": o.note,
               "a": o.a, "b": o.b, "c": o.c, "p_before": upd.p_before, "theta_before": s.theta, "var_before": s.var,
               "recall_before": rec, "theta_after": after.theta, "var_after": after.var, "fsrs_review": review,
               "fsrs_grade": g, "fsrs_s_after": mem.s if mem else None, "fsrs_d_after": mem.d if mem else None,
               "status_before": mastery.status_at(s, at), "status_after": status, "due_before": s.next_check_at,
               "due_after": after.next_check_at, "fsrs_from_course": review and from_course,
               "independent_recall": independent}
        return after, row

    # -- one event ---------------------------------------------------------------------------------------------
    def apply(self, e: Event, ctx: StudentContext, scale: float) -> tuple[list[SkillState], list[dict]]:
        at = utc(e.at)
        fsrs = Fsrs(self.weights, scale)
        context = e.context if isinstance(e, AnswerEvent) else "practice"
        states, rows = [], []
        for o in self.observations(e):
            s = ctx.get_state(o.skill_id)
            if s is None:
                s = self.new_state(e.student_id, o.skill_id, at, ctx, fsrs)
            elif s.updated_at is not None and at < s.updated_at:
                raise ValueError(f"event {e.event_id} at {at} is older than the state of {o.skill_id} "
                                 f"({s.updated_at}); events must arrive in time order")
            new, row = self.step(s, o, at, isinstance(e, AnswerEvent), fsrs)
            row.update(event_id=e.event_id, student_id=e.student_id, at=at, kind=e.kind, event=e.to_json(),
                       fsrs_scale=scale, item_version=self.items.version, context=context)
            states.append(new)
            rows.append(row)
        return states, rows

    def view(self, s: SkillState, now: datetime, scale: float) -> View:
        now = utc(now)
        fsrs = Fsrs(self.weights, scale)
        rec = fsrs.recall_at(s.memory, now)
        v = memory.var_eff(s.var, rec, self.cfg)
        mean, low = belief.mastery(s.theta, v, s.b_ref, self.cfg, recall=rec)
        return View(s.student_id, s.skill_id, mastery.status_at(s, now), s.theta, v, mean, low, rec, s.next_check_at,
                    s.n_answers, s.passed_items, s.prior_source, s)


def item_bank(conn: psycopg.Connection, kg, version: int, cfg: Config, seed_missing: bool) -> item_params.ItemBank:
    """Question difficulties under `version`. With `seed_missing`, a question with no seed yet is seeded in the
    database (live engine); without, its seed is only computed (replay writes nothing)."""
    calibrated = {q: b for q, (b, _, _) in store.item_version(conn, version)[0].items()}

    def missing(q: str) -> float:
        b = item_params.to_b(kg.question(q)[0], cfg)
        if seed_missing:
            conn.execute("INSERT INTO cl_p2_item_seed (question_id, rank, prior_b) VALUES (%s, %s, %s) "
                         "ON CONFLICT (question_id) DO NOTHING", (q, kg.question(q)[0], b))
            return store.item_seeds_one(conn, q)
        return b

    return item_params.ItemBank(version, calibrated, store.item_seeds(conn), missing)


class Engine:
    """The live engine over Postgres. One event is one transaction: states locked, updated, logged.

    The config, FSRS weights and question difficulties are the versions active when the Engine is built; a new
    version from a nightly job is picked up by building a new Engine."""

    def __init__(self, conn: psycopg.Connection):
        self.conn = conn
        store.migrate(conn)
        self.config_version, self.cfg = store.active_config(conn)
        self.fsrs_version, weights = store.active_fsrs(conn)
        store.seed_items(conn, self.cfg)
        self.item_version = store.active_items(conn)
        self.kg = store.KG(conn)
        self.core = Core(self.kg, self.cfg, weights, item_bank(conn, self.kg, self.item_version, self.cfg, True))

    def set_grades(self, student_id: str, grades: list[prior.CourseGrade], source: str = "record",
                   recorded_at: datetime | None = None) -> None:
        with self.conn.transaction():
            store.set_grades(self.conn, student_id, grades, source, recorded_at)

    def context(self, student_id: str, at: datetime, lock: bool = False) -> StudentContext:
        conn = self.conn
        all_states = store.load_states(conn, student_id, lock=lock)
        facts = store.facts_at(conn, student_id, at)
        spread = spread_rows(store.onboarding_answers(conn, student_id, independent_only=True))
        return StudentContext(facts, all_states.get, lambda: all_states, spread)

    def on_event(self, e: Event) -> list[SkillState]:
        """Apply one event. An event id already in the log is ignored (safe to resend)."""
        conn = self.conn
        with conn.transaction():
            if store.event_logged(conn, e.event_id):
                return []
            store.ensure_student(conn, e.student_id)
            scale = store.student_scale(conn, e.student_id)
            ctx = self.context(e.student_id, utc(e.at), lock=True)
            states, rows = self.core.apply(e, ctx, scale)
            for s, row in zip(states, rows, strict=True):
                store.save_state(conn, s, ENGINE_VERSION, self.config_version)
                store.append_log(conn, {**row, "config_version": self.config_version,
                                        "fsrs_version": self.fsrs_version})
            return states

    def read(self, student_id: str, skill_id: str, now: datetime) -> View:
        """The skill as of `now`. A skill never answered shows its starting guess (nothing is written)."""
        return self.read_many(student_id, [skill_id], now)[0]

    def read_many(self, student_id: str, skill_ids: list[str], now: datetime) -> list[View]:
        """Several skills as of `now`, reading the student's facts and states once."""
        now = utc(now)
        ctx = self.context(student_id, now)
        scale = store.student_scale(self.conn, student_id)
        fsrs = Fsrs(self.core.weights, scale)
        out = []
        for skill_id in skill_ids:
            skill = self.kg.canonical(skill_id)
            s = ctx.get_state(skill) or self.core.new_state(student_id, skill, now, ctx, fsrs)
            out.append(self.core.view(s, now, scale))
        return out

    def read_all(self, student_id: str, now: datetime) -> list[View]:
        """Every skill the student has a state for."""
        scale = store.student_scale(self.conn, student_id)
        return [self.core.view(s, now, scale) for s in store.load_states(self.conn, student_id).values()]


class ReplayCache:
    """What replays can share: the graph, and each version's config, FSRS weights and question difficulties."""

    def __init__(self, conn: psycopg.Connection):
        self.kg = store.KG(conn)
        self.cfg: dict[int, Config] = {}
        self.fsrs: dict[int, tuple[float, ...]] = {}
        self.items: dict[tuple[int, int], item_params.ItemBank] = {}

    def core(self, conn: psycopg.Connection, cv: int, fv: int, iv: int, overrides: dict | None) -> Core:
        if cv not in self.cfg:
            self.cfg[cv] = store.config_version(conn, cv)
        if fv not in self.fsrs:
            self.fsrs[fv] = store.fsrs_version(conn, fv)
        cfg = replace(self.cfg[cv], **overrides) if overrides else self.cfg[cv]
        key = (iv, cv)  # seeds depend on the difficulty mapping in the config, never on prior settings
        if key not in self.items:
            self.items[key] = item_bank(conn, self.kg, iv, self.cfg[cv], False)
        return Core(self.kg, cfg, self.fsrs[fv], self.items[key])


def replay(conn: psycopg.Connection, student_id: str, overrides: dict | None = None,
           rows_out: list[dict] | None = None, cache: ReplayCache | None = None) -> dict[str, SkillState]:
    """Rebuild a student's states from cl_p2_answer_log and the recorded facts alone, each event with the config, FSRS
    weights, student scale and question difficulties it was applied with, and the facts recorded by its time.
    Writes nothing. `overrides` replaces config values in every version (the nightly prior fit tries settings this
    way); `rows_out` collects the log rows the replay would write; `cache` shares the graph and versions across
    replays."""
    cache = cache or ReplayCache(conn)
    history = store.FactsHistory(conn, student_id)
    cores: dict[tuple[int, int, int], Core] = {}
    states: dict[str, SkillState] = {}
    spread: list[tuple[str, float, float, float, float]] = []
    for raw, cv, fv, scale, iv in store.log_events(conn, student_id):
        core = cores.get((cv, fv, iv))
        if core is None:
            core = cores[(cv, fv, iv)] = cache.core(conn, cv, fv, iv, overrides)
        e = evidence.event_from_json(raw)
        snapshot = dict(states)
        ctx = StudentContext(history.at(utc(e.at)), snapshot.get, lambda s=snapshot: s, list(spread))
        new, rows = core.apply(e, ctx, scale)
        for s in new:
            states[s.skill_id] = s
        spread += [(r["skill_id"], r["y"], r["weight"], r["b"], r["c"]) for r in rows
                   if r["context"] == "onboarding" and r["kind"] == "answer" and r["weight"] > 0
                   and r["independent_recall"]]
        if rows_out is not None:
            rows_out += [{**r, "cfg": core.cfg} for r in rows]
    return states
