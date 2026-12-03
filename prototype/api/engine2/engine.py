"""The state and mastery engine's entry points (ARCHITECTURE.md section 6).

    eng = Engine(store.connect())
    eng.on_event(AnswerEvent(...))       # one answer or one total score: updates state, writes the log, one transaction
    eng.read(student, skill, now)        # the state as of `now`, with forgetting worked in; writes nothing
    replay(conn, student)                # every state rebuilt from the log alone
    python -m experiments.prototype_2.calibrate   # nightly: new question difficulties from the day's answers

`Core` holds the per-event logic with no database access, so the live engine and the replay share it exactly.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime

import psycopg

from prototype.api.engine2 import belief, evidence, item_params, mastery, memory, prior, store, triggers
from prototype.api.engine2.config import Config
from prototype.api.engine2.evidence import AnswerEvent, Event, Observation
from prototype.api.engine2.mastery import PROVEN, SkillState
from prototype.api.engine2.memory import Fsrs

ENGINE_VERSION = "p2-state-0.1"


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


class Core:
    """Event -> new states and log rows. No database: the graph comes in as `kg` (store.KG or anything with the same
    methods), states through `get_state`."""

    def __init__(self, kg, cfg: Config, weights: tuple[float, ...], items: item_params.ItemBank):
        self.kg, self.cfg, self.weights, self.items = kg, cfg, weights, items
        self._b_ref: dict[str, float] = {}

    # -- inputs ------------------------------------------------------------------------------------------------
    def b_ref(self, skill: str) -> float:
        """The median difficulty of the skill's questions under the active question version (fixed per Core, so
        cached)."""
        if skill not in self._b_ref:
            b = self.items.b
            skill_items = [b(q) for q in self.kg.skill_questions(skill)]
            course_items = [] if skill_items else [b(q) for q in self.kg.course_questions(skill)]
            self._b_ref[skill] = item_params.b_ref(skill_items, course_items)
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

    def new_state(self, student: str, skill: str, at: datetime, grades: list[prior.CourseGrade],
                  get_state: Callable[[str], SkillState | None]) -> SkillState:
        b = self.b_ref(skill)
        taught = self.kg.courses(skill)
        mine = [g for g in grades if g.course_id in taught and g.completed_at <= at]
        pre = [s.theta for p in self.kg.prereqs(skill) if (s := get_state(p)) is not None and s.n_answers > 0]
        p = prior.initial(b, mine, pre, at, self.cfg)
        return SkillState(student, skill, p.theta, p.var, b, prior_source=p.source, updated_at=at)

    def unit_inputs(self, e: Event) -> list[dict]:
        by_unit = {}
        for obs in self.observations(e):
            unit = self.kg.units(self.cfg.practice_units).get(obs.skill_id)
            if unit is None:
                continue
            b_ref = item_params.b_ref([self.items.b(q) for q in unit.item_ids], [])
            last, _ = by_unit.get(unit.id, (None, b_ref))
            factors = obs.factors
            if last is not None:
                factors = replace(factors, t_skill=factors.t_skill + last.factors.t_skill)
            b = b_ref if not isinstance(e, AnswerEvent) and e.difficulty is None else obs.b
            by_unit[unit.id] = replace(obs, skill_id=unit.id, b=b, w=factors.weight(self.cfg), factors=factors), b_ref
        return [{"observation": asdict(obs), "b_ref": b_ref} for _, (obs, b_ref) in sorted(by_unit.items())]

    def apply_units(self, e: Event, inputs: list[dict], get_state: Callable[[str], SkillState | None],
                    scale: float) -> list[tuple[SkillState, dict]]:
        at = utc(e.at)
        fsrs = Fsrs(self.weights, scale)
        updates = []
        for item in inputs:
            raw, b = item["observation"], item["b_ref"]
            obs = Observation(**{**raw, "factors": evidence.Factors(**raw["factors"])})
            before = get_state(obs.skill_id)
            if before is None:
                before = SkillState(e.student_id, obs.skill_id, b, self.cfg.var_max, b)
            elif at < before.updated_at:
                raise ValueError("unit events must arrive in time order")
            updates.append(self.step(before, obs, at, isinstance(e, AnswerEvent), fsrs))
        return updates

    # -- one observation ---------------------------------------------------------------------------------------
    def step(self, s: SkillState, o: Observation, at: datetime, single: bool, fsrs: Fsrs) -> tuple[SkillState, dict]:
        cfg = self.cfg
        rec = fsrs.recall_at(s.memory, at)
        v_eff = memory.var_eff(s.var, rec, cfg)
        upd = belief.update(s.theta, v_eff, o.y, o.w, o.a, o.b, o.c, cfg)
        counted = o.w > 0
        mem, review, g = s.memory, False, None
        if counted and o.memory_event and memory.is_review(s.memory, at):
            g = memory.grade(o.y >= .5, o.hinted_or_slow, o.fast, o.b, s.theta)
            mem = fsrs.start(g, at) if s.memory is None else fsrs.review(s.memory, g, at)
            review = True
        passed = s.passed_items
        if o.passed and o.question_id and o.question_id not in passed:
            passed = (*passed, o.question_id)
        after = replace(s, theta=upd.theta, var=upd.var, memory=mem, passed_items=passed,
                        last_was_miss=(o.y < 0.5) if (counted and single) else s.last_was_miss,
                        n_answers=s.n_answers + (1 if counted else 0), updated_at=at)
        status, clear = mastery.next_status(s, after, at, single, o.y >= .5, counted, upd.var, cfg,
                                            proof_eligible=o.proof_eligible)
        if clear:
            after = mastery.cleared(after)
        if status != PROVEN or mem is None:
            due = None
        elif s.status != PROVEN or (review and o.proof_eligible):
            due = fsrs.due_at(mem, cfg.desired_retention)
        else:
            due = s.due_at
        after = replace(after, status=status, due_at=due)
        row = {"skill_id": s.skill_id, "question_id": o.question_id, "y": o.y, "weight": o.w, "note": o.note,
               "a": o.a, "b": o.b, "c": o.c, "p_before": upd.p_before, "theta_before": s.theta, "var_before": s.var,
               "recall_before": rec, "theta_after": after.theta, "var_after": after.var, "fsrs_review": review,
               "fsrs_grade": g, "fsrs_s_after": mem.s if mem else None, "fsrs_d_after": mem.d if mem else None,
               "status_before": mastery.status_at(s, at), "status_after": status, "due_before": s.due_at,
               "due_after": due, "factors": o.factors}
        return after, row

    # -- one event ---------------------------------------------------------------------------------------------
    def apply(self, e: Event, grades: list[prior.CourseGrade], get_state: Callable[[str], SkillState | None],
              scale: float) -> tuple[list[SkillState], list[dict]]:
        at = utc(e.at)
        fsrs = Fsrs(self.weights, scale)
        states, rows = [], []
        for o in self.observations(e):
            s = get_state(o.skill_id)
            if s is None:
                s = self.new_state(e.student_id, o.skill_id, at, grades, get_state)
            elif s.updated_at is not None and at < s.updated_at:
                raise ValueError(f"event {e.event_id} at {at} is older than the state of {o.skill_id} "
                                 f"({s.updated_at}); events must arrive in time order")
            new, row = self.step(s, o, at, isinstance(e, AnswerEvent), fsrs)
            row.update(event_id=e.event_id, student_id=e.student_id, at=at, kind=e.kind, event=e.to_json(),
                       fsrs_scale=scale, item_version=self.items.version)
            states.append(new)
            rows.append(row)
        return states, rows

    def view(self, s: SkillState, now: datetime, scale: float) -> View:
        now = utc(now)
        fsrs = Fsrs(self.weights, scale)
        rec = fsrs.recall_at(s.memory, now)
        v = memory.var_eff(s.var, rec, self.cfg)
        mean, low = belief.mastery(s.theta, v, s.b_ref, self.cfg)
        return View(s.student_id, s.skill_id, mastery.status_at(s, now), s.theta, v, mean, low, rec, s.due_at,
                    s.n_answers, s.passed_items, s.prior_source, s)


def item_bank(conn: psycopg.Connection, kg, version: int, cfg: Config, seed_missing: bool) -> item_params.ItemBank:
    """Question difficulties under `version`. With `seed_missing`, a question with no seed yet is seeded in the
    database (live engine); without, its seed is only computed (replay writes nothing)."""
    calibrated = {q: b for q, (b, _, _) in store.item_version(conn, version)[0].items()}

    def missing(q: str) -> float:
        raw = kg.raw_difficulty(q)
        b = (raw - 10) / 2 if raw is not None else item_params.to_b(kg.question(q)[0], cfg)
        if seed_missing:
            conn.execute("INSERT INTO p2_item_seed (question_id, rank, prior_b) VALUES (%s, %s, %s) "
                         "ON CONFLICT (question_id) DO NOTHING", (q, kg.question(q)[0], b))
            return store.item_seeds_one(conn, q)
        return b

    return item_params.ItemBank(version, calibrated, store.item_seeds(conn), missing)


class Engine:
    """The live engine over Postgres. One event is one transaction: states locked, updated, logged.

    The config, FSRS weights and question difficulties are the versions active when the Engine is built; a new
    version from a nightly job is picked up by building a new Engine."""

    def __init__(self, conn: psycopg.Connection, *, migrate: bool = True, seed_all: bool = True,
                 read_only: bool = False, initialize_versions: bool = True):
        self.conn = conn
        if migrate:
            store.migrate(conn)
        with conn.transaction():
            self.config_version, self.cfg = store.active_config(conn, initialize=initialize_versions)
            self.fsrs_version, weights = store.active_fsrs(conn, initialize=initialize_versions)
            if seed_all:
                store.seed_items(conn, self.cfg)
            self.item_version = store.active_items(conn, initialize=initialize_versions)
            self.kg = store.KG(conn)
            items = item_bank(conn, self.kg, self.item_version, self.cfg, seed_missing=not read_only)
            self.core = Core(self.kg, self.cfg, weights, items)

    def set_grades(self, student_id: str, grades: list[prior.CourseGrade]) -> None:
        with self.conn.transaction():
            store.set_grades(self.conn, student_id, grades)

    def on_event(self, e: Event) -> list[SkillState]:
        """Apply one event. An event id already in the log is ignored (safe to resend)."""
        states, _ = self.record(e)
        return states

    def record(self, e: Event, trigger_inputs: dict | None = None) -> tuple[list[SkillState], list[tuple[SkillState, dict]]]:
        conn = self.conn
        with conn.transaction():
            conn.execute("LOCK TABLE p2_answer_log IN ROW EXCLUSIVE MODE")
            store.ensure_student(conn, e.student_id)
            store.lock_student(conn, e.student_id)
            if store.event_logged(conn, e.event_id):
                return [], []
            if isinstance(e, AnswerEvent) and e.first_attempt and not e.legacy_weight:
                e = replace(e, first_attempt=not store.has_answered(conn, e.student_id, e.question_id))
            grades = store.grades(conn, e.student_id)
            scale = store.student_scale(conn, e.student_id)
            cache: dict[str, SkillState | None] = {}

            def get_state(skill: str) -> SkillState | None:
                if skill not in cache:
                    cache[skill] = store.load_states(conn, e.student_id, [skill], lock=True).get(skill)
                return cache[skill]

            states, rows = self.core.apply(e, grades, get_state, scale)
            inputs = self.core.unit_inputs(e)
            ids = [item["observation"]["skill_id"] for item in inputs]
            current = store.load_states(conn, e.student_id, ids, unit=True) if ids else {}
            unit_updates = self.core.apply_units(e, inputs, current.get, scale)
            for s, row in zip(states, rows, strict=True):
                cache[s.skill_id] = s
                store.save_state(conn, s, ENGINE_VERSION, self.config_version)
                row["event"]["unit_inputs"] = inputs
                log_id = store.append_log(conn, {**row, "config_version": self.config_version,
                                                "fsrs_version": self.fsrs_version})
                store.save_factors(conn, log_id, row["factors"], row["weight"])
            for s, row in unit_updates:
                store.save_state(conn, s, ENGINE_VERSION, self.config_version, unit=True)
                if isinstance(e, AnswerEvent):
                    measures = triggers.history(conn, e.student_id, s.skill_id, e, row)
                    counted = row["weight"] > 0
                    inputs = triggers.Inputs(utc(e.at), e.event_id, row["p_before"] if counted else None,
                                             row["y"] if counted else None, **measures,
                                             misconception=row["note"] == "misconception", **(trigger_inputs or {}))
                    triggers.record(conn, e.student_id, s.skill_id, inputs)
            return states, unit_updates

    def read(self, student_id: str, skill_id: str, now: datetime) -> View:
        """The skill as of `now`. A skill never answered shows its prior (nothing is written)."""
        skill = self.kg.canonical(skill_id)
        states = store.load_states(self.conn, student_id)
        s = states.get(skill)
        if s is None:
            s = self.core.new_state(student_id, skill, utc(now), store.grades(self.conn, student_id), states.get)
        return self.core.view(s, now, store.student_scale(self.conn, student_id))

    def read_all(self, student_id: str, now: datetime) -> list[View]:
        """Every skill the student has a state for."""
        scale = store.student_scale(self.conn, student_id)
        return [self.core.view(s, now, scale) for s in store.load_states(self.conn, student_id).values()]


def replay(conn: psycopg.Connection, student_id: str, *, unit: bool = False) -> dict[str, SkillState]:
    """Rebuild a student's states from p2_answer_log and p2_course_grade alone, each event with the config, FSRS
    weights, student scale and question difficulties it was applied with. Writes nothing."""
    kg = store.KG(conn)
    grades = store.grades(conn, student_id)
    cores: dict[tuple[int, int, int], Core] = {}
    states: dict[str, SkillState] = {}
    for raw, cv, fv, scale, iv in store.log_events(conn, student_id):
        core = cores.get((cv, fv, iv))
        if core is None:
            cfg = store.config_version(conn, cv)
            items = item_bank(conn, kg, iv, cfg, False)
            core = cores[(cv, fv, iv)] = Core(kg, cfg, store.fsrs_version(conn, fv), items)
        event = evidence.event_from_json(raw)
        if unit:
            new = [s for s, _ in core.apply_units(event, raw.get("unit_inputs", []), states.get, scale)]
        else:
            new, _ = core.apply(event, grades, states.get, scale)
        for s in new:
            states[s.skill_id] = s
    return states
