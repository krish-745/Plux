"""The seam over tech-2's engine (experiments/prototype_1_3, with the codex engine fixes ported in): one Buddy, one
Store, one clock per student.

Everything here mirrors how the engine's own runs drive it (full_run.py, real_run.py):
- the world is real_run.make_world() on the CSE graph, with belief variant V7 installed for the process;
- the D019 preset (trusted fast-K proof, D017's wheel-spin and review ladder, one re-plan per block);
- answers become EvidenceEvents the way real_run.run_student builds them.
The Buddy is built with llm=None, so a re-plan never waits on a model (NFR-01). The model words the change later,
in explain.py, through the LiteLLM wrapper.
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import threading
from contextlib import ExitStack
from math import isfinite
from pathlib import Path

from experiments.prototype_1_3 import daily_review
from experiments.prototype_1_3 import diagnostic as calibration_check
from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3 import macro
from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3 import settings as engine_settings
from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
from experiments.prototype_1_3.academic_record import ACADEMIC_RECORD_SCHEMA, ACADEMIC_RECORD_VIEW_SCHEMA, transcript_entries
from experiments.prototype_1_3.event_store import CORE_TABLES, TABLES, Store
from experiments.prototype_1_3.orchestrator import Buddy, PlanInvalid
from experiments.prototype_1_3.outcomes import blocked_answer, planning_answer
from experiments.prototype_1_3.real_run import ACTIVITY_SIGNAL, DAYS_PER_WEEK, make_world
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, EvidenceEvent, StudentProfile

from prototype.api import db, kg_read, pg_graph
from prototype.api.config import DEMO_STUDENTS, get_p1_settings

BELIEF_VARIANT = "V7_floor_decay"  # the variant tech-2's full runs use
PROOF_TRUST = {"machine-checked", "person-checked", "calibrated"}
DEMO = DEMO_STUDENTS  # the demo's walk-through students (config.DEMO_STUDENTS), listed first
log = logging.getLogger(__name__)
MIN_WEEKLY_HOURS, MAX_WEEKLY_HOURS = 1, 40


# The engine's tables in Postgres (schema `engine` of the one database), with the same columns as the engine's own
# SQLite SCHEMA (experiments/prototype_1_3/event_store.py). JSON stays in text columns so the engine reads it unchanged;
# plan_versions gets a rowid, which admin.py's activity feed orders by (it was SQLite's implicit rowid).
ENGINE_SCHEMA = """
CREATE TABLE students (student_id text PRIMARY KEY, profile_json text NOT NULL);
CREATE TABLE evidence_log (event_id bigint PRIMARY KEY, student_id text NOT NULL, payload_json text NOT NULL);
CREATE INDEX evidence_log_student ON evidence_log (student_id, event_id);
CREATE TABLE student_skill_state (student_id text, skill_id text, state_json text NOT NULL,
                                  PRIMARY KEY (student_id, skill_id));
CREATE TABLE plan_versions (student_id text, version int, trigger text, trigger_event_id bigint,
                            plan_json text NOT NULL, delta_json text, rowid bigserial UNIQUE,
                            PRIMARY KEY (student_id, version));
CREATE TABLE admin_log (id bigserial PRIMARY KEY, action text NOT NULL, payload_json text NOT NULL);
CREATE TABLE proof_preset (preset text NOT NULL);
""" + ACADEMIC_RECORD_SCHEMA + daily_review.TABLES_SQL


class P1Store(Store):
    """The engine's Store, kept in Postgres (schema `engine`) instead of a SQLite file (6.4: one database).
    The engine's Store drops its tables whenever it is built. Keep them when the schema already has a run,
    so a restart doesn't wipe the students' history. reset_all() still drops and rebuilds, as the engine means.
    `path` is kept for the old signature and ignored."""

    def __init__(self, kg, calib, path=None, dsn: str | None = None, schema: str = "engine"):
        from prototype.api.pgshim import PgConn

        self._gen: dict[str, int] = {}  # V8 latency: bumped on every belief write; keys the caches below
        self._raw_cache: dict[str, tuple] = {}
        self._plan_cache: dict[str, tuple] = {}
        self.kg = kg
        self.calib = calib
        self.now_days = None
        self.db = PgConn(dsn or get_p1_settings().database_url, schema)
        self._keep = True
        self._create()
        self.db.commit()
        self._keep = False

    # ---- V8 latency: one parse and one projection per (student, belief write, clock), not five per request ----
    # Profiled 17 Nov: a 3-answer submit spent 0.88 of 1.4 s re-parsing and re-projecting ~1,600 beliefs five times.
    # Every belief write goes through _write_states (append_event, replay, add_student, admin replays), and a reset
    # rebuilds the tables through _create; both clear the cache. Callers get a fresh dict; the states are shared and
    # are never mutated in place by the engine (it uses model_copy).

    def _write_states(self, student_id: str, states: dict) -> None:
        super()._write_states(student_id, states)
        self._gen[student_id] = self._gen.get(student_id, 0) + 1
        self._raw_cache.pop(student_id, None)
        self._plan_cache.pop(student_id, None)

    def forget_cached(self, student_id: str | None = None) -> None:
        """For code that writes student_skill_state with raw SQL (deleting a throwaway copy)."""
        if student_id is None:
            self._raw_cache.clear()
            self._plan_cache.clear()
        else:
            self._raw_cache.pop(student_id, None)
            self._plan_cache.pop(student_id, None)

    def states(self, student_id: str) -> dict:
        key = self._gen.get(student_id, 0)
        hit = self._raw_cache.get(student_id)
        if hit is None or hit[0] != key:
            raw = super().states(student_id)
            missing = self.kg.micro.keys() - raw.keys()
            if missing:
                # A catalogue upgrade can add skills after a learner's first plan.
                priors = self.priors(self.profile(student_id))
                raw.update((skill, priors[skill]) for skill in missing)
            hit = (key, raw)
            self._raw_cache[student_id] = hit
        return dict(hit[1])

    def planning_states(self, student_id: str) -> dict:
        from experiments.prototype_1_3 import kt_engine as kt

        if self.now_days is None:
            return _core_loop_overlay(student_id, super().planning_states(student_id))
        key = (self._gen.get(student_id, 0), self.now_days, id(kt.project_state_at))
        hit = self._plan_cache.get(student_id)
        if hit is None or hit[0] != key:
            hit = (key, super().planning_states(student_id))
            self._plan_cache[student_id] = hit
        return _core_loop_overlay(student_id, dict(hit[1]))

    # ---- S6: answers on a flagged generated question are held out of the evidence (flags.py) ----

    def _held(self, sid: str) -> set[str]:
        from prototype.api import flags

        return flags.held_questions(sid)

    def _rebuild(self, profile: StudentProfile, events: list[EvidenceEvent], skip: set[str], *, log_reviews=False) -> dict:
        states = self.priors(profile)
        if log_reviews:
            daily_review.clear(self.db, profile.student_id)
        for e in events:
            if skip and e.item_id and kg_read.question_id(e.item_id) in skip:
                continue
            prev = states[e.node_id]
            states[e.node_id] = self._apply(prev, e, self.calib)
            if log_reviews:
                daily_review.record(self.db, e, prev, states[e.node_id])
        return states

    def replayed_states(self, profile: StudentProfile, *, events: list[EvidenceEvent] | None = None,
                        log_reviews: bool = False) -> dict:
        """The engine's replay, minus held answers, plus one guard: a topic with a held answer is Proven only if it
        is Proven with the held answers counted too, so flagging a miss can't earn proof."""
        held = self._held(profile.student_id)
        events = self.events(profile.student_id) if events is None else events
        states = self._rebuild(profile, events, held, log_reviews=log_reviews)
        if held:
            full = self._rebuild(profile, events, set())
            for t in {e.node_id for e in events if e.item_id and kg_read.question_id(e.item_id) in held}:
                if states[t].proficiency_demonstrated and not full[t].proficiency_demonstrated:
                    states[t] = states[t].model_copy(
                        update={"proficiency_demonstrated": False, "next_review_day": None, "review_k": 0})
        return states

    def _assessment_proof(
        self, e: EvidenceEvent, pending: list[EvidenceEvent], *, unhinted_only: bool = False,
    ) -> AssessmentProof:
        question = kg_read.question_id(e.item_id)
        with db.cursor() as cur:
            cur.execute("SELECT trust, needs_figure FROM kg_questions WHERE id = %s", (question,))
            row = cur.fetchone()
            trust = row["trust"] if row else None
            key = kg_read.key_for(question) if trust in PROOF_TRUST else None
            eligible = bool(key and key[0].gradable and not row["needs_figure"])
            if not eligible:
                return AssessmentProof(question_id=question, trust=trust, eligible=False, strong=False, unseen=False,
                                       confident_eligible=False if unhinted_only else None)
            hint_items = [question, f"quiz_{question}__{e.node_id}", f"ex_{question}__{e.node_id}"]
            if unhinted_only:
                hint_items.append(e.item_id)
            cur.execute(
                "SELECT EXISTS (SELECT 1 FROM p1_shown WHERE student_id = %s AND question_id = %s) AS revealed, "
                "MAX(data->>'rung') AS rung FROM p1_events WHERE student_id = %s AND kind = 'hint_given' "
                "AND data->>'item' = ANY(%s)",
                (e.student_id, question, e.student_id, hint_items),
            )
            exposure = cur.fetchone()
        prior_answers = self.db.execute(
            "SELECT json_extract(payload_json, '$.item_id'), json_extract(payload_json, '$.timestamp_days') "
            "FROM evidence_log WHERE student_id = ?",
            (e.student_id,),
        )
        seen_days = [day for item, day in prior_answers if item and kg_read.question_id(item) == question]
        seen_days.extend(prev.timestamp_days for prev in pending
                         if prev.item_id and kg_read.question_id(prev.item_id) == question)
        revealed = exposure["revealed"] or exposure["rung"] == "3"
        unseen = not (exposure["rung"] or revealed or seen_days)
        this_week = e.timestamp_days // DAYS_PER_WEEK
        eligible = not revealed and not any(day is None or day // DAYS_PER_WEEK == this_week for day in seen_days)
        confident_eligible = (eligible and not exposure["rung"] and e.attempts == 1) if unhinted_only else None
        strong = (e.signal_type in {"diagnostic_quiz", "final_exam"} and e.attempts == 1
                  and unseen)
        return AssessmentProof(question_id=question, trust=trust, eligible=eligible, strong=strong, unseen=unseen,
                               confident_eligible=confident_eligible)

    def prepare_event(self, event: EvidenceEvent, pending: list[EvidenceEvent]) -> EvidenceEvent:
        e = event
        rule = engine_settings.ACTIVE["proof_rule"]
        if (rule in {"trusted_fast_elo", "confident_elo"} and e.proof is None and not e.calibration_check
                and e.item_id and e.signal_type not in ("module_completion", "board_practice")):
            proof = self._assessment_proof(e, pending, unhinted_only=rule == "confident_elo")
            return e.model_copy(update={"proof": proof})
        return e

    def append_event(self, e, *, commit: bool = True):
        e = self.prepare_event(e, [])
        e, prev, new = super().append_event(e, commit=commit)
        if not e.calibration_check and self._held(e.student_id):
            new = self.replay(e.student_id, commit=commit)[e.node_id]
        return e, prev, new

    def _create(self) -> None:
        self.forget_cached()  # a reset drops and rebuilds every table
        if self._keep:
            have = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if set(CORE_TABLES) <= have:
                if "academic_record" not in have:
                    self.db.executescript(ACADEMIC_RECORD_SCHEMA)
                if "academic_record_pending" not in have:
                    self.db.executescript(ACADEMIC_RECORD_VIEW_SCHEMA)
                if not set(daily_review.LOG_TABLES) <= have:
                    self.db.executescript(daily_review.TABLES_SQL)
                if "proof_preset" not in have:
                    self.db.execute("CREATE TABLE proof_preset (preset text NOT NULL)")
                return
        self.db.executescript("DROP VIEW IF EXISTS academic_record_current; DROP TABLE IF EXISTS academic_record_pending;")
        for t in TABLES:
            self.db.execute(f"DROP TABLE IF EXISTS {t}")
        self.db.executescript(ENGINE_SCHEMA)
        self.db.executescript(ACADEMIC_RECORD_VIEW_SCHEMA)


def sync_proof_states(store, buddy, preset: str, at=lambda sid: None) -> list[str]:
    """Proof-3: the stored topic states are only as good as the proof preset they were computed under. When the store's
    record differs from `preset` (or is missing), replay every student with evidence under the active preset, re-plan
    those with a plan (T7, naming the rule), then record the preset. A second call does nothing. The caller has
    already made `preset` the active one. Returns the students replayed."""
    from experiments.prototype_1_3 import triggers

    if store.proof_preset() == preset:
        return []
    rule = engine_settings.PRESETS[preset]["proof_rule"]
    students = [r[0] for r in store.db.execute(
        "SELECT DISTINCT evidence_log.student_id FROM evidence_log JOIN students USING (student_id) "
        "ORDER BY evidence_log.student_id"
    ).fetchall()]
    for sid in students:
        at(sid)
        store.replay(sid)
        if store.latest_plan(sid) is not None:
            buddy._replan_macro(sid, triggers.T7, f"replayed evidence under the {preset} proof rule ({rule})")
    store.set_proof_preset(preset)
    return students


def infeasible_groups(e: BaseException) -> list[str]:
    """The rule groups in the planner's "rules alone are infeasible: [...]" error (Adobe case 8: no plan exists).
    Empty for any other error."""
    m = re.search(r"rules alone are infeasible: \[(.*)\]", str(e))
    return re.findall(r"'([^']+)'", m.group(1)) if m else []


def infeasible_words(e: BaseException) -> str:
    """The same, in words for the student: which institute rules can't all hold together."""
    gs = infeasible_groups(e)
    if not gs:
        return ""
    words = []
    for g in gs:
        if m := re.fullmatch(r"CREDIT_CAP_S(\d+)", g):
            words.append(f"the credit limit for semester {m.group(1)}")
        elif m := re.fullmatch(r"PROGRAMME_CORE_([A-Z0-9]+)", g):
            words.append(f"compulsory course {m.group(1)}")
        elif m := re.fullmatch(r"PREREQ_([A-Z0-9]+)", g):
            words.append(f"the prerequisites of {m.group(1)}")
        else:
            words.append(g.replace("_", " ").lower())
    return ("No valid plan exists with that: it can't fit " + ", ".join(words)
            + ". Nothing was changed.")


def index_resources(kg) -> None:
    """V8 latency: `KnowledgeGraph.resources_for` scans every resource on each call (0.3 s of a 1.4 s submit).
    Same result, served from an index built once per resources dict. It rebuilds itself if the dict is replaced or
    changes size (a course-data edit that reloads the graph)."""
    cache: dict = {}

    def resources_for(micro: str):
        res = kg.resources
        if cache.get("_of") != (id(res), len(res)):
            idx: dict = {}
            for r in res.values():
                idx.setdefault(r.micro, []).append(r)
            for v in idx.values():
                v.sort(key=lambda r: r.id)
            cache.clear()
            cache.update(idx=idx, _of=(id(res), len(res)))
        return list(cache["idx"].get(micro, ()))

    kg.resources_for = resources_for


class World:
    def __init__(self) -> None:
        s = get_p1_settings()
        self.lock = threading.RLock()
        self._stack = ExitStack()
        self.preset = s.preset
        engine_settings.use(s.preset)
        self._stack.enter_context(V.installed(V.VARIANTS[BELIEF_VARIANT]))
        from prototype.api import programmes

        programmes.install()  # each student planned against their own programme's courses in the merged graph
        self.kg, self.c2l = pg_graph.make_world() if s.kg_from_pg else make_world()  # R8: the graph from Postgres
        index_resources(self.kg)  # V8 latency
        self.store = P1Store(self.kg, Calibration())  # Postgres schema `engine` (6.4), not P1_DATA_DIR/engine.sqlite
        rules = {**REAL_RULES, "sprint_trigger": os.environ.get("P1_SPRINT_TRIGGER", "weak_mock")}
        self.buddy = Buddy(self.store, rules=rules, llm=None)
        # Seed students: the synthetic profiles in git (evals/students, stream 2). Only the visible profile is read;
        # the hidden truth next to it is for the eval harness and never enters the app.
        root = s.students_dir
        ids = list(s.students) if s.students else R.student_ids(root)
        # the three walk-through students first (README), then the rest in id order
        self.seed_ids = sorted(ids, key=lambda x: (DEMO.index(x) if x in DEMO else len(DEMO), x))
        self.raw = {sid: _read_profile(root, sid) for sid in self.seed_ids}
        self.profiles = {sid: R.profile_dict(p, self.kg, self.c2l) for sid, p in self.raw.items()}
        self.card_outside = R.extend_card_leaves({}, self.kg)[1]  # card -> outside-the-syllabus skills (fix 4)
        # A student past semester 1 with courses on record but none mapped means the course-code map is missing:
        # every earlier course would turn into a backlog and squeeze the programme out of the plan. Fail loudly.
        lost = [sid for sid, p in self.raw.items()
                if p["semester"] > 1 and p["courses_completed"] and not self.profiles[sid]["completed_courses"]]
        if lost:
            raise RuntimeError(f"completed courses did not map to the graph for {lost[:5]}...: build "
                               "experiments/prototype_1_3/data/real/course_alias.json (python -m "
                               "experiments.prototype_1_3.course_alias) and rebuild the image")
        self.extra_unplanned = []
        self._extra_ids = set()
        try:
            # a narrowed seed (P1_STUDENTS) stays narrowed: the extras join only the full seed
            extra_profiles = [] if s.students else json.loads(s.extra_profiles.read_text(encoding="utf-8"))
        except FileNotFoundError:
            log.info("Extra profiles file missing: %s", s.extra_profiles)
            extra_profiles = []
        yaml_ids = set(R.student_ids(root))
        for raw in extra_profiles:
            sid = raw["id"]
            if sid in yaml_ids or sid in self.raw:
                continue
            self.raw[sid] = raw
            self.profiles[sid] = R.profile_dict(raw, self.kg, self.c2l)
            self._extra_ids.add(sid)
            if raw["semester"] > 1 and raw["courses_completed"] and not self.profiles[sid]["completed_courses"]:
                self.extra_unplanned.append(sid)
                log.warning("Extra profile %s has no mapped completed courses", sid)
        self.seed_ids = sorted(self.raw, key=lambda x: (DEMO.index(x) if x in DEMO else len(DEMO), x))
        self._event_id = 0
        self.resetting = False
        if not self._has_students():
            self.reset()
        else:
            self._event_id = self._max_event_id()
        self._upgrade_proof_states()

    def _upgrade_proof_states(self) -> list[str]:
        """Replay stored states once when the active proof preset is not the one they were computed under."""
        return sync_proof_states(self.store, self.buddy, self.preset, self._at)

    @property
    def student_ids(self) -> list[str]:
        """Seed students first (in seed order), then students who joined through onboarding, oldest first."""
        return self.seed_ids + [sid for sid in self._joined() if sid not in self.raw]

    def _joined(self) -> list[str]:
        """Onboarded students that exist in both stores (the onboarding record in Postgres and the engine store)."""
        with db.cursor() as cur:
            cur.execute("SELECT student_id FROM p1_onboarding WHERE student_id IS NOT NULL ORDER BY finished_at, id")
            ids = [r["student_id"] for r in cur.fetchall()]
        if not ids:
            return []
        have = {r[0] for r in self.store.db.execute("SELECT student_id FROM students").fetchall()}
        return [sid for sid in ids if sid in have]

    def is_seed(self, sid: str) -> bool:
        return sid in self.raw

    def add_student(self, profile: dict, diagnostic: list[dict]) -> int | dict:
        """A student who joined through onboarding: store the profile, write the onboarding check's graded answers
        as calibration evidence before the first plan. Placement answers never count toward practice proof.

        Diagnostic answers are checked in memory before saving anything. Returns the first version or a refusal."""
        with self.lock:
            p = StudentProfile(**profile)
            if p.student_id in self.raw or p.student_id in set(self._joined()):
                raise ValueError(f"{p.student_id} already exists")
            raw = self.store.priors(p)
            pending = []
            for k, a in enumerate(diagnostic):
                event = self.store.prepare_event(EvidenceEvent(
                    event_id=0, student_id=p.student_id, node_id=a["micro"], item_id=a["item_id"],
                    signal_type="diagnostic_quiz", raw_score=100.0 if a["correct"] else 0.0, attempts=1,
                    time_spent_mins=max(0.0, float(a.get("minutes") or 0.0)),
                    expected_time_mins=float(a.get("expected_minutes") or 5.0), timestamp_days=0.001 * (k + 1),
                    calibration_check=calibration_check.FIRST_CHECK_ID), pending)
                raw[event.node_id] = self.store._apply(raw[event.node_id], event, self.store.calib)
                pending.append(event)
            day = 0.001 * (len(pending) + 1) if pending else 0.0
            previous_day = self.store.now_days
            self.store.now_days = day
            try:
                out = self.buddy.prepare_initial_plan(p, self.store.project_states(raw))
            finally:
                self.store.now_days = previous_day
            if "error" in out:
                return out
            self.set_clock(p.student_id, day)
            self.store.now_days = day
            self.store.add_student(p)
            self.store.db.commit()
            from prototype.api import calendar_student

            calendar_student.pin_anchor(p.student_id, day, p)  # day 0 is the join date, so Today starts on the real date
            for event in pending:
                self.store.append_event(event)
            return self.buddy.save_initial_plan(p.student_id, out["plan"])["version"]

    # ---- state ----

    def _has_students(self) -> bool:
        """The store holds every seed student (onboarded students may sit beside them): keep it. Otherwise reset."""
        rows = self.store.db.execute("SELECT student_id FROM students").fetchall()
        return set(self.seed_ids) <= {r[0] for r in rows}

    def _max_event_id(self) -> int:
        try:
            r = self.store.db.execute("SELECT max(event_id) FROM evidence_log").fetchone()
            return int(r[0] or 0)
        except Exception:
            return 0

    def reset(self) -> None:
        """Back to the seed: the engine's own reset, our tables, then a first plan per student."""
        with self.lock:
            self.resetting = True
            try:
                self._reset()
            finally:
                self.resetting = False

    def _reset(self) -> None:
        # back to the seed: the engine drops every student (onboarded ones too) and our tables are emptied,
        # p1_onboarding included, so a reset restores exactly the original state (PS 6.1)
        self.buddy.reset_all([self.profiles[s] for s in self.seed_ids])
        self.store.set_proof_preset(self.preset)  # seed states are priors: nothing to replay on the next start
        # the engine's reset builds a fresh graph for the planner and the store; point the world at that same one,
        # so the screens, the admin console and the planner never read two different graphs after a reset
        self.kg = self.buddy.kg
        index_resources(self.kg)  # V8 latency
        db.reset_p1_tables()
        from prototype.api import core_loop_runtime

        core_loop_runtime.reset_learners()  # CoreLoop's learner state goes with the rest; its bank and versions stay
        self._event_id = 0
        aliases = R.load_aliases()
        for sid in self.seed_ids:
            self.set_clock(sid, 0.0)
            self._at(sid)
            self.store.seed_academic_record(sid, transcript_entries(
                self.profiles[sid]["completed_courses"], self.raw[sid]["courses_completed"], aliases
            ))
            try:
                # an extra profile (seed_data/student_profiles.json) that fails to seed or plan is noted and skipped;
                # a profile from evals/students (the demo students among them) still stops the seed
                self._seed_outside_claims(sid)
                self._seed_outside_diagnostic(sid)
                self._seed_evening_windows(sid)
                result = self.buddy.initial_plan(sid)
                if sid in self._extra_ids and "error" in result:
                    if sid not in self.extra_unplanned:
                        self.extra_unplanned.append(sid)
                    log.warning("Extra profile %s did not plan: %s", sid, result["error"])
            except Exception:
                if sid not in self._extra_ids:
                    raise
                if sid not in self.extra_unplanned:
                    self.extra_unplanned.append(sid)
                log.exception("Extra profile %s did not plan", sid)

    def outside_claims(self, sid: str) -> list[str]:
        """The seed profile's claims on outside skills (founder, design, quant drills): card -> outside skills."""
        return sorted({s for cl in self.raw[sid].get("skill_claims") or []
                       for s in self.card_outside.get(cl["card"], [])})

    def _seed_evening_windows(self, sid: str) -> None:
        """Evening free windows from the student's weekly hours when they have none, so the week is placed on days
        (calendar_student.seed_evening_windows)."""
        from prototype.api import calendar_student

        calendar_student.seed_evening_windows(sid, self.profiles[sid].get("weekly_hours_available", 8.0))

    def outside_claim_levels(self, sid: str) -> dict[str, float]:
        """The seed profile's claimed level (realdata.CLAIM_LEVEL) on each outside skill, the highest when several."""
        out: dict[str, float] = {}
        for cl in (self.raw.get(sid) or {}).get("skill_claims") or []:
            lvl = R.CLAIM_LEVEL.get(cl.get("level"))
            for s in self.card_outside.get(cl["card"], []) if lvl is not None else []:
                out[s] = max(out.get(s, 0.0), lvl)
        return out

    def outside_diagnostic(self, sid: str) -> dict[str, dict]:
        """The seed profile's diagnostic on outside skills (card -> its outside skills): skill -> {score, strong, as_of}.
        A skill under several diagnosed cards takes the mean score; strong only when every one of them is strong."""
        acc: dict[str, list[dict]] = {}
        for d in self.raw[sid].get("diagnostic") or []:
            if d.get("score_pct") is None:
                continue
            for s in self.card_outside.get(d["card"], []):
                acc.setdefault(s, []).append(d)
        return {s: {"score": round(sum(float(d["score_pct"]) for d in ds) / len(ds) / 100.0, 3),
                    "strong": all(R.is_strong_diagnostic(d) for d in ds),
                    "as_of": max((str(d["as_of"]) for d in ds if d.get("as_of")), default=None)}
                for s, ds in sorted(acc.items())}

    def _seed_outside_diagnostic(self, sid: str) -> None:
        from prototype.api import progress

        progress.seed_outside_diagnostic(sid, self.outside_diagnostic(sid))

    def _seed_outside_claims(self, sid: str) -> None:
        from prototype.api import progress

        progress.seed_profile_claims(sid, self.outside_claims(sid))

    def clock(self, sid: str) -> float:
        with db.cursor() as cur:
            cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (sid,))
            r = cur.fetchone()
        return float(r["now_days"]) if r else 0.0

    def calendar_frozen(self, sid: str, first: int, last: int) -> set[int]:
        from prototype.api.calendar_student import frozen_days
        return frozen_days(self, sid, first, last)

    def week_of(self, sid: str, plan: dict) -> dict:
        """The week the app serves for this saved plan: the core loop planner's (core_loop_planner), or the plan's own
        week under P1_WEEK_PLANNER=p1_3 or when the planner fails."""
        from prototype.api import core_loop_planner

        week = plan.get("week", {})
        if week.get("source") == core_loop_planner.MARK and core_loop_planner.enabled():
            return week  # World.latest already put the core loop's week in
        return core_loop_planner.serve(self, sid, week)

    def calendar_blocks(self, sid: str, week: dict, context: dict | None = None) -> tuple[list[dict], list[str]]:
        from prototype.api import calendar_student
        from experiments.prototype_1_3.micro import bridge
        context = context or calendar_student.week(self, sid)
        budget = int(week.get("budget_minutes") or week.get("budget") or 0)
        course_topics = {code: set(course.teaches) for code, course in self.kg.courses.items()}
        stress = any(day["phase"] == "EXAM_WINDOW" or calendar_student._heavy_fest(day)
                     for day in context["days"])
        revision = []
        if stress:
            states = self.states(sid)
            for course in self.profile(sid).registered_courses:
                for topic in sorted(course_topics.get(course, ())):
                    state = states.get(topic)
                    if state and (state.assessments_taken or state.proficiency_demonstrated):
                        block = bridge(topic, self.kg, state, fresh=True)
                        if block["items"]:
                            block["course"] = course
                            revision.append(block)
        return calendar_student.adjust_week(week.get("blocks", []), budget, context, course_topics, revision)

    def set_clock(self, sid: str, days: float) -> None:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO p1_clock (student_id, now_days) VALUES (%s, %s) "
                "ON CONFLICT (student_id) DO UPDATE SET now_days = EXCLUDED.now_days",
                (sid, days),
            )

    def _at(self, sid: str) -> float:
        """Point the shared store's clock at this student before any engine call (one lock for all)."""
        now = self.clock(sid)
        self.store.now_days = now
        return now

    def latest(self, sid: str) -> tuple[int, dict]:
        """The saved plan, with the week every screen reads coming from the core loop's planner (core_loop_planner;
        P1_WEEK_PLANNER=p1_3 or a planner failure keeps the saved week)."""
        r = self.store.latest_plan(sid)
        if r is None:
            raise KeyError(sid)
        from prototype.api import core_loop_planner

        return core_loop_planner.with_core_loop_week(self, sid, r)

    def latest_or_none(self, sid: str) -> tuple[int, dict] | None:
        """`latest` (core loop week included), or None when the student has no plan yet."""
        return None if self.store.latest_plan(sid) is None else self.latest(sid)

    def profile(self, sid: str):
        return self.store.profile(sid)

    def verified_readback(self, sid: str, version: int) -> dict:
        """Verify the saved plan against the stored profile and beliefs under the student's clock."""
        self._at(sid)
        if isinstance(self.store, P1Store):
            self.store.forget_cached(sid)
        saved_version, plan = self.latest(sid)
        if saved_version != version or not self.buddy.valid_candidate(
            plan, self.profile(sid), self.store.planning_states(sid)
        ):
            raise PlanInvalid(f"Saved plan {version} failed readback verification")
        return plan

    def states(self, sid: str):
        with self.lock:
            self._at(sid)
            return self.store.planning_states(sid)

    def apply_restart_check(self, sid: str, topic: str, check_id: str, answers: list[dict],
                            submission_hash: str) -> dict:
        """Save the new observations, verified plan, and restart receipt in one PG transaction."""
        from prototype.api import planlog

        with self.lock:
            now = self._at(sid)
            before = planlog.inputs_of(self, sid)
            db_conn = self.store.db
            old = self.latest(sid)[1]
            explanation_count = len(self.buddy.explanations)
            try:
                for answer in answers:
                    item = self.kg.resources[answer["item_id"]]
                    event, _, _ = self.store.append_event(EvidenceEvent(
                        student_id=sid, event_id=0, node_id=topic, item_id=item.id,
                        signal_type="diagnostic_quiz", raw_score=100 if answer["correct"] else 0,
                        time_spent_mins=answer["seconds"] / 60, expected_time_mins=max(1, item.minutes),
                        timestamp_days=now, calibration_check=check_id,
                    ), commit=False)
                plan = self.buddy._compose(sid, self.buddy._kept_macro(sid, old), old.get("remediation", {}),
                                           old.get("decisions", {}))
                out = self.buddy._finish(sid, plan, "NO_TRIGGER", "You completed a short check after a break.",
                                         event.event_id, {}, [], record_edit=True, commit=False)
                receipt = {"status": "completed", "check_id": check_id, "topic": topic,
                           "asked": len(answers), "right": sum(a["correct"] for a in answers),
                           "version": out["version"]}
                db_conn.execute(
                    "INSERT INTO public.p1_plan_meta "
                    "(student_id, version, origin, kind, control, inputs_before, inputs_after, payload, day) "
                    "VALUES (?, ?, 'evidence', 'restart', 'log_only', ?::jsonb, ?::jsonb, ?::jsonb, ?)",
                    (sid, out["version"], json.dumps(before), json.dumps(planlog.inputs_of(self, sid)),
                     json.dumps({"receipt": receipt, "submission_hash": submission_hash}), now),
                )
                db_conn.commit()
            except Exception:
                db_conn.rollback()
                self.store.forget_cached(sid)
                del self.buddy.explanations[explanation_count:]
                raise
            self._event_id = max(self._event_id, event.event_id)
            return receipt

    def apply_strength_check(self, sid: str, check_id: str, answers: list[dict], reason: str) -> dict:
        """A graded strength test-out for a student who already has a record (the onboarding replay's Prove it):
        each answer is check evidence on its own question's topic, dated the student's today, like a restart check.
        It moves the topic's estimate, never practice proof. Then the plan is re-composed, and the plan log says
        why, in one PG transaction. One per check_id: a second call returns the first receipt."""
        from prototype.api import planlog

        with self.lock:
            prior = self.strength_receipt(sid, check_id)
            if prior:
                return {**prior["receipt"], "already": True}
            now = self._at(sid)
            before = planlog.inputs_of(self, sid)
            db_conn = self.store.db
            old = self.latest(sid)[1]
            explanation_count = len(self.buddy.explanations)
            try:
                event = None
                for answer in answers:
                    item = self.kg.resources[answer["item_id"]]
                    event, _, _ = self.store.append_event(EvidenceEvent(
                        student_id=sid, event_id=0, node_id=item.micro, item_id=item.id,
                        signal_type="diagnostic_quiz", raw_score=100 if answer["correct"] else 0,
                        time_spent_mins=answer["seconds"] / 60, expected_time_mins=max(1, item.minutes),
                        timestamp_days=now, calibration_check=check_id,
                    ), commit=False)
                if event is None:
                    raise ValueError("a strength check needs at least one answer")
                plan = self.buddy._compose(sid, self.buddy._kept_macro(sid, old), old.get("remediation", {}),
                                           old.get("decisions", {}))
                out = self.buddy._finish(sid, plan, "NO_TRIGGER", reason, event.event_id, {}, [],
                                         record_edit=True, commit=False)
                receipt = {"status": "completed", "check_id": check_id, "asked": len(answers),
                           "right": sum(bool(a["correct"]) for a in answers), "version": out["version"],
                           "topics": sorted({self.kg.resources[a["item_id"]].micro for a in answers})}
                db_conn.execute(
                    "INSERT INTO public.p1_plan_meta "
                    "(student_id, version, origin, kind, control, inputs_before, inputs_after, payload, day) "
                    "VALUES (?, ?, 'evidence', 'evidence', 'log_only', ?::jsonb, ?::jsonb, ?::jsonb, ?)",
                    (sid, out["version"], json.dumps(before), json.dumps(planlog.inputs_of(self, sid)),
                     json.dumps({"receipt": receipt, "strength_check": check_id}), now),
                )
                db_conn.commit()
            except Exception:
                db_conn.rollback()
                self.store.forget_cached(sid)
                del self.buddy.explanations[explanation_count:]
                raise
            self._event_id = max(self._event_id, event.event_id)
            return receipt

    def strength_receipt(self, sid: str, check_id: str) -> dict | None:
        with db.cursor() as cur:
            cur.execute("SELECT payload FROM p1_plan_meta WHERE student_id = %s AND payload->>'strength_check' = %s",
                        (sid, check_id))
            row = cur.fetchone()
        return row["payload"] if row else None

    def restart_receipt(self, sid: str, check_id: str) -> dict | None:
        with db.cursor() as cur:
            cur.execute("SELECT payload FROM p1_plan_meta WHERE student_id = %s AND kind = 'restart' "
                        "AND payload->'receipt'->>'check_id' = %s", (sid, check_id))
            row = cur.fetchone()
        return row["payload"] if row else None

    # ---- evidence ----

    def _event(self, sid: str, micro: str, item: dict, score: float, attempts: int, minutes: float, t: float):
        self._event_id += 1
        return EvidenceEvent(
            event_id=self._event_id,
            student_id=sid,
            node_id=micro,
            item_id=item["id"],
            signal_type=ACTIVITY_SIGNAL.get(item.get("activity"), "diagnostic_quiz"),
            raw_score=score,
            attempts=max(1, attempts),
            time_spent_mins=max(0.0, minutes),
            expected_time_mins=float(item.get("minutes") or 10),
            timestamp_days=t,
        )

    def submit_mock(self, sid: str, graded: list[dict], exam: bool = True) -> dict:
        """A timed mock test (PS 2.4): graded [{micro, item, correct, minutes}] across topics, recorded as exam-strength
        evidence (`final_exam`, the engine's heaviest signal), one re-plan for the whole test."""
        with self.lock:
            now = self._at(sid)
            events = []
            for k, g in enumerate(graded):
                ev = self._event(sid, g["micro"], g["item"], 100.0 if g["correct"] else 0.0,
                                 g.get("attempts", 1), g["minutes"],
                                 now + 0.01 * (k + 1))
                events.append(ev.model_copy(update={"signal_type": "final_exam"}) if exam else ev)
            if not events:
                return {"changed": False, "version": self.latest(sid)[0], "triggers": ["NO_EVIDENCE"], "delta": None}
            next_day = now + 0.01 * (len(events) + 1)
            self.store.now_days = next_day
            try:
                with self.store.write_batch():
                    reason = None
                    if exam:
                        score = sum(g["correct"] for g in graded) / len(graded)
                        profile = self.profile(sid)
                        misses = sorted({g["micro"] for g in graded if not g["correct"]})
                        previous = self.buddy.sprint_reason(profile)
                        proposed = profile.model_copy(update={"last_mock_score": score, "last_mock_goal": profile.goal_id,
                                                             "last_mock_misses": misses})
                        if self.buddy.sprint_reason(proposed) == "weak_mock":
                            reason = f"your {score:.0%} mock score opened a sprint on the topics you missed"
                        elif previous == "weak_mock":
                            reason = f"your {score:.0%} mock score ended the sprint"
                        self.store.update_profile(proposed)
                    out = self.buddy.process_events(events, edit_reason=reason)
            except PlanInvalid as e:
                self.store.now_days = now
                if isinstance(self.store, P1Store):
                    self.store.forget_cached(sid)
                return {"changed": False, "version": self.latest(sid)[0], "triggers": ["PLAN_INVALID"],
                        "delta": None, "invalid": str(e)}
            self.set_clock(sid, next_day)
            return _plain(out)

    def submit_board_tap(self, sid: str, micro: str, item_id: str, correct: bool) -> dict:
        """X5: one graded tap on a Board `ask` beat is a light practice signal (`board_practice`, the smallest weight).
        Only a correct tap is recorded; a wrong one writes nothing, so it can never lower mastery. No re-plan: it
        never proves a topic, so it changes no plan."""
        if not correct:
            return {"recorded": False}
        with self.lock:
            now = self._at(sid)
            ev = self._event(sid, micro, {"id": item_id}, 100.0, 1, 0.0, now)
            ev = ev.model_copy(update={"signal_type": "board_practice"})
            _, prev, new = self.store.append_event(ev)
            return {"recorded": True, "score_before": round(prev.predicted_mean, 4),
                    "score_after": round(new.predicted_mean, 4), "proven": new.proficiency_demonstrated}

    def submit_block(self, sid: str, micro: str, graded: list[dict], source: str | None = None) -> dict:
        """graded: [{item, correct: bool, attempts, minutes}] for one topic. One re-plan for the block.
        `source` (a label such as "block" or "livesim") also sends each graded answer to the core loop
        (core_loop_runtime.bridge); the block route bridges itself, with the hints and seconds it knows."""
        out = self._submit_block(sid, micro, graded)
        if source:
            _bridge_graded(self, sid, micro, graded, source)
        return out

    def _submit_block(self, sid: str, micro: str, graded: list[dict]) -> dict:
        with self.lock:
            now = self._at(sid)
            events = [
                self._event(sid, micro, g["item"], 100.0 if g["correct"] else 0.0, g["attempts"], g["minutes"],
                            now + 0.01 * (k + 1))
                for k, g in enumerate(graded)
            ]
            if not events:
                return {"changed": False, "version": self.latest(sid)[0], "triggers": ["NO_EVIDENCE"], "delta": None}
            self.set_clock(sid, now + 0.01 * (len(events) + 1))
            try:
                out = self.buddy.process_events(events)
            except PlanInvalid as e:
                return {"changed": False, "version": self.latest(sid)[0], "triggers": ["PLAN_INVALID"],
                        "delta": None, "invalid": str(e)}
            return _plain(out)

    def submit_market_assessment(self, sid: str, scenario: str, project: str,
                                 checks: dict[str, bool], minutes: float) -> bool:
        """Record a server-scored Studio scenario once, using the standard mastery and replanning path."""
        with self.lock:
            prefix = f"studio_market:{scenario}:"
            item_id = f"{prefix}{project}"
            previous = next((event for event in self.store.events(sid)
                             if event.item_id and event.item_id.startswith(prefix)), None)
            if previous is not None:
                return previous.item_id == item_id

            now = self._at(sid)
            events = []
            for skill, passed in checks.items():
                proof = AssessmentProof(question_id=f"{prefix}{skill}", trust="machine-checked",
                                        eligible=True, strong=True, unseen=True, confident_eligible=True)
                events.append(EvidenceEvent(event_id=0, student_id=sid, node_id=skill,
                                            item_id=item_id, signal_type="tma_project",
                                            raw_score=100 if passed else 0, time_spent_mins=minutes,
                                            expected_time_mins=8, timestamp_days=now, proof=proof))
            if not events:
                return False
            try:
                with self.store.write_batch():
                    self.buddy.process_events(events)
            except Exception:
                if isinstance(self.store, P1Store):
                    self.store.forget_cached(sid)
                raise
            return True

    def simulate_week(self, sid: str, quality: str, seed: int = 0) -> dict:
        """Answer this week's items as a strong or weak student would (PS section 7), then move the clock a week.
        The simulator's own logic, with a fixed seed so a rerun gives the same answers."""
        p_right = {"strong": 0.9, "weak": 0.25}.get(quality, 0.6)
        with self.lock:
            v0, plan = self.latest(sid)
            rng = random.Random(f"{sid}-{v0}-{quality}-{seed}")
            blocks, _ = self.calendar_blocks(sid, self.week_of(sid, plan))
            items = [(b["micro"], it) for b in blocks for it in b["items"]
                     if it["activity"] in ACTIVITY_SIGNAL]
            outs, block, cur = [], [], None
            for micro, it in items:
                if cur is not None and micro != cur:
                    outs.append(self.submit_block(sid, cur, block))
                    block = []
                cur = micro
                block.append({"item": it, "correct": rng.random() < p_right, "attempts": 1,
                              "minutes": float(it["minutes"])})
            if block:
                outs.append(self.submit_block(sid, cur, block))
            self.advance(sid, DAYS_PER_WEEK)
            v1 = self.latest(sid)[0]
            trig = sorted({t for o in outs for t in o.get("triggers", []) if t not in ("NO_TRIGGER",)})
            return {"answered": len(items), "blocks": len(outs), "version_from": v0, "version_to": v1,
                    "triggers": trig}

    def advance(self, sid: str, days: float) -> float:
        with self.lock:
            now = self.clock(sid) + days
            self.set_clock(sid, now)
            if self.buddy.rules.get("sprint_trigger") == "days_to_exam" and self.store.latest_plan(sid):
                self._at(sid)
                self.buddy.refresh_exam_week(sid)
            return now

    # ---- commands ----

    def command(self, sid: str, name: str, *args) -> dict:
        with self.lock:
            self._at(sid)
            fn = {
                "reject_course": self.buddy.reject_course,
                "change_goal": self.buddy.change_goal,
                "choose_option": self.buddy.choose_option,
            }[name]
            return _plain(fn(sid, *args))

    def options(self, sid: str) -> dict:
        with self.lock:
            self._at(sid)
            return self.buddy.options(sid)

    # ---- Part 4 §4.3: one way to make a change, a dry run on a copy first, and throwaway copies ----

    # every p1_* table that holds a row per student; a copy's rows go from all of them
    COPY_TABLES = ("p1_clock", "p1_explanations", "p1_change_feedback", "p1_flag_events", "p1_events", "p1_shown",
                   "p1_turns", "p1_memory", "p1_flags", "p1_sessions", "p1_threads", "p1_session_notes",
                   "p1_memory_log", "p1_memory_tombstones", "p1_instructions", "p1_vectors", "p1_proposals",
                   "p1_plan_meta", "p1_nudges", "p1_tool_calls", "p1_spoken", "p1_voice_pending", "p1_goal_mock", "p1_calendar_settings", "p1_calendar_exams", "p1_calendar_slots",
                   "p1_calendar_busy")
    INVERSE = {"set_hours": "set_hours", "change_goal": "change_goal", "reject_course": "restore_course",
               "choose_option": "clear_option"}
    TIERS = {"reject_course": 2, "choose_option": 2, "set_hours": 2, "change_goal": 3, "restore_course": 2,
             "clear_option": 2}

    def copy(self, sid: str, tag: str, claims: dict | None = None) -> str:
        """A throwaway copy of a student: the same profile, the same answers so far, a fresh plan replayed on top.
        Ids carry a '~' and are hidden everywhere. A second copy made while the first is alive gets a number."""
        with self.lock:
            live = self.__dict__.setdefault("_live_copies", set())
            cid, k = f"{sid}~{tag}", 1
            while cid in live:
                k += 1
                cid = f"{sid}~{tag}{k}"
            self.drop(cid)  # a copy left over from a crashed request
            live.add(cid)
            upd = {"student_id": cid}
            if claims is not None:
                upd["self_declared_skills"] = claims
            p = self.store.profile(sid).model_copy(update=upd)
            self.set_clock(cid, 0.0)
            self._at(cid)
            self.store.add_student(p)
            self.store.db.commit()
            self.buddy.initial_plan(cid)
            evs = [e.model_copy(update={"student_id": cid}) for e in self.store.events(sid)]
            if evs:
                self._at(cid)
                self.buddy.process_events(evs)
            self.set_clock(cid, self.clock(sid))
            from prototype.api import calendar_student
            calendar_student.copy_calendar(self, sid, cid)
            # carry the choices made since (decisions live in the plan): the copy re-plans from the same inputs
            v, plan = self.latest(sid)
            if plan.get("decisions"):
                cv, cplan = self.latest(cid)
                if cplan.get("decisions") != plan["decisions"]:
                    cplan = {**cplan, "decisions": plan["decisions"]}
                    self.store.save_plan(cid, cplan, "COPY", None, None)
            return cid

    def drop(self, cid: str) -> None:
        if "~" not in cid:
            raise ValueError("only a copy can be dropped")
        self.__dict__.setdefault("_live_copies", set()).discard(cid)
        with self.lock:
            for t in ("students", "evidence_log", "student_skill_state", "plan_versions"):
                self.store.db.execute(f"DELETE FROM {t} WHERE student_id=?", (cid,))
            self.store.db.commit()
        with db.cursor() as cur:
            for t in self.COPY_TABLES:
                cur.execute("SELECT to_regclass(%s) IS NOT NULL AS ok", (t,))
                if cur.fetchone()["ok"]:
                    cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (cid,))

    def remove_student(self, sid: str) -> dict:
        """Dev tools: delete a student who joined through onboarding, everywhere `drop` reaches plus every public
        table with a student_id column (p1_onboarding included), so onboarding can be run again from nothing.
        Seed students and copies are refused: the seed comes back only through the admin reset."""
        if sid in self.raw or sid in self.seed_ids:
            raise ValueError(f"{sid} is a seed student; use the admin reset")
        if "~" in sid:
            raise ValueError("a copy is dropped, not removed")
        removed: dict[str, int] = {}
        with self.lock:
            for t in ("students", "evidence_log", "student_skill_state", "plan_versions"):
                n = self.store.db.execute(f"DELETE FROM {t} WHERE student_id=?", (sid,)).rowcount
                if n:
                    removed[f"engine.{t}"] = n
            self.store.db.commit()
        with db.cursor() as cur:
            cur.execute("SELECT table_name FROM information_schema.columns WHERE table_schema='public' "
                        "AND column_name='student_id' ORDER BY table_name")
            tables = [r["table_name"] for r in cur.fetchall()]
            for t in tables:
                cur.execute(f'DELETE FROM "{t}" WHERE student_id=%s', (sid,))
                if cur.rowcount:
                    removed[t] = cur.rowcount
        from prototype.api import offrecord

        offrecord.forget_student(sid)
        return removed

    @staticmethod
    def _refused(out: dict) -> dict:
        detail = out["detail"]
        return {**out, "valid": False, "changed": False, "blocked_by": detail["rule_text"],
                "nearest": detail["nearest"]}

    def preview_hours(self, p: StudentProfile, value) -> dict:
        """Check the requested budget, or verify the closest supported budget with no writes."""
        try:
            hours = float(value)
        except (TypeError, ValueError):
            hours = float("nan")
        if not isfinite(hours):
            return blocked_answer("WEEKLY_HOURS", "Weekly study hours must be a finite number from 1 to 40.")
        states = self.store.planning_states(p.student_id)
        limit = min(max(hours, MIN_WEEKLY_HOURS), MAX_WEEKLY_HOURS)
        proposed = p.model_copy(update={"weekly_hours_available": limit})
        if hours != limit:
            nearest = None
            try:
                self.buddy.prepare_profile(proposed, states)
            except (macro.RulesInfeasible, macro.PlanningTimeout, PlanInvalid):
                pass
            else:
                nearest = f"{limit:g} hours per week"
            return blocked_answer("WEEKLY_HOURS", "Weekly study hours must be between 1 and 40.", nearest)
        try:
            plan, mus = self.buddy.prepare_profile(proposed, states)
        except (macro.RulesInfeasible, macro.PlanningTimeout) as error:
            return planning_answer(error)
        except PlanInvalid:
            return blocked_answer("plan_invalid", "The proposed study plan failed verification.")
        return {"plan": plan, "mus": mus, "profile": proposed}

    def apply(self, sid: str, kind: str, payload: dict) -> dict:
        """Run one plan change. Returns the engine's result with valid=True, or {valid: False, blocked_by} when a
        rule refuses it (PlanInvalid, ValueError, KeyError). Nothing is half-applied: a refused change leaves the
        profile as it was."""
        from experiments.prototype_1_3 import triggers

        with self.lock:
            self._at(sid)
            p = self.profile(sid)
            before = p.model_copy(deep=True)
            batched = ("set_placement", "record_assessment", "undo_assessment", "set_exam_date")
            ordered_goal = kind == "change_goal" and "goal_ids" in payload
            try:
                if kind == "reject_course":
                    out = self.buddy.reject_course(sid, str(payload["code"]))
                elif kind == "restore_course":
                    out = self.buddy.restore_course(sid, str(payload["code"]))
                elif kind == "change_goal":
                    goal_id = str(payload["goal_id"])
                    if ordered_goal:
                        with self.store.write_batch():
                            if goal_id == p.goal_id:
                                out = {"changed": False, "version": self.latest(sid)[0]}
                            else:
                                out = self.buddy.change_goal(sid, goal_id, require_route=True)
                            if "error" not in out and p.goal_ids == payload.get("if_goal_ids", p.goal_ids):
                                current = self.profile(sid)
                                if current.goal_ids != payload["goal_ids"]:
                                    self.store.update_profile(current.model_copy(update={"goal_ids": payload["goal_ids"]}))
                    else:
                        out = self.buddy.change_goal(sid, goal_id, require_route=True)
                elif kind == "set_interests":
                    with self.store.write_batch():
                        if p.interests != payload["micro_ids"]:
                            self.store.update_profile(p.model_copy(update={"interests": payload["micro_ids"]}))
                        out = self.buddy.reorder_week(sid)
                elif kind == "choose_option":
                    out = self.buddy.choose_option(sid, str(payload["choice"]), payload.get("topic"))
                elif kind == "clear_option":
                    out = self.buddy.clear_option(sid, str(payload["topic"]), payload.get("goal_id"))
                elif kind in batched:
                    try:
                        with self.store.write_batch():
                            if kind == "set_placement":
                                out = self.buddy.set_placement(sid, payload["course"], payload["semester"])
                            elif kind == "record_assessment":
                                out = self.buddy.record_assessment(sid, payload["skill"], payload["score"],
                                                                   payload["count"])
                            elif kind == "undo_assessment":
                                out = self.buddy.undo_assessment(sid, payload["version"])
                            else:
                                out = self.buddy.set_exam_date(sid, payload["exam_date"])
                    finally:
                        if isinstance(self.store, P1Store):
                            self.store.forget_cached(sid)
                elif kind == "set_hours":
                    candidate = self.preview_hours(p, payload.get("hours_per_week"))
                    if "error" in candidate:
                        return self._refused(candidate)
                    proposed = candidate["profile"]
                    reason = f"weekly hours changed from {p.weekly_hours_available:g} to {proposed.weekly_hours_available:g}"
                    with self.store.write_batch():
                        self.store.update_profile(proposed)
                        out = self.buddy._finish(sid, candidate["plan"], triggers.T5, reason, None, {}, candidate["mus"])
                else:
                    raise KeyError(f"unknown change {kind}")
            except (PlanInvalid, ValueError, KeyError, RuntimeError) as e:
                if type(e) is RuntimeError and not infeasible_groups(e):
                    raise  # an unexpected engine error, not a refusal
                self.store.update_profile(before)  # a refused change leaves no trace on the profile
                if (kind == "change_goal" and isinstance(e, (RulesInfeasible, PlanningTimeout, PlanInvalid))
                        and self.store.latest_plan(sid) is None):
                    raise  # the goal endpoint returns a structured first-plan refusal
                msg = infeasible_words(e) or (e.args[0] if e.args else type(e).__name__)
                return {"valid": False, "blocked_by": str(msg), "changed": False}
            if isinstance(out, dict) and out.get("error") == "blocked":  # a rule refused it (outcomes.blocked)
                self.store.update_profile(before)
                return self._refused(out)
            return {**_plain(out), "valid": True}

    def preview(self, sid: str, kind: str, payload: dict) -> dict:
        """The dry run (Part 4 §4.3): the change on a copy of the student. {valid, blocked_by?, nearest?, delta,
        version_from}. The live student is never touched. Cached for the life of the plan version."""
        import json as _json

        if kind == "undo_assessment":
            from experiments.prototype_1_3 import triggers
            from experiments.prototype_1_3.orchestrator import diff

            with self.lock:
                self._at(sid)
                v = self.latest(sid)[0]
                candidate = self.buddy.prepare_assessment_undo(sid, payload["version"])
                if "error" in candidate:
                    return {**self._refused(candidate), "version_from": v, "delta": None}
                delta = diff(candidate["current"], candidate["plan"], v, v + 1, triggers.T5,
                             "put back the reported assessment", {}, [])
                return {"valid": True, "version_from": v, "delta": delta.model_dump(), "changed": True}

        v = self.latest(sid)[0]
        key = (sid, v, kind, _json.dumps(payload, sort_keys=True, default=str))
        cache = self.__dict__.setdefault("_previews", {})
        if key in cache:
            return cache[key]
        with self.lock:
            self._at(sid)
            if kind == "set_hours":
                candidate = self.preview_hours(self.profile(sid), payload.get("hours_per_week"))
            elif kind == "change_goal":
                candidate = self.buddy.preview_goal(sid, str(payload.get("goal_id")))
            else:
                candidate = {}
            if "error" in candidate:
                return {**self._refused(candidate), "version_from": v, "delta": None}
            cid = self.copy(sid, "pv")
            try:
                out = self.apply(cid, kind, payload)
                res = {"valid": out["valid"], "version_from": v, "delta": out.get("delta"),
                       "changed": out.get("changed", False), "blocked_by": out.get("blocked_by")}
                if not out["valid"]:
                    return {**res, **out}
            finally:
                self.drop(cid)
        if len(cache) > 500:
            cache.clear()
        cache[key] = res
        return res

    def admin_edit_score(self, sid: str, event_id: int, score: float) -> dict:
        with self.lock:
            self._at(sid)
            out = _plain(self.buddy.admin_edit_score(sid, event_id, score))
        _log_admin(self, sid, out)
        return out

    # ---- p1.1 C1: admin edits that take effect (PS 6.1). New methods only; nothing above changes. ----

    def admin_replan(self, sids: list[str], reason: str) -> dict[str, dict]:
        """Re-plan each student with the T7 admin-edit reason. {sid: {status, version, error}}: status is replanned
        (a new version), unchanged (checked, same plan), invalid (the new plan failed our checks, the old one stays)
        or failed. Never raises for one student."""
        from experiments.prototype_1_3 import triggers

        out: dict[str, dict] = {}
        with self.lock:
            for sid in sids:
                if self.store.latest_plan(sid) is None:  # no plan to rebuild (e.g. past the planning horizon)
                    out[sid] = {"status": "no_plan", "version": None}
                    continue
                try:
                    self._at(sid)
                    r = self.buddy._replan_macro(sid, triggers.T7, reason)
                    out[sid] = {"status": "replanned" if r.get("changed") else "unchanged", "version": r["version"]}
                    _log_admin(self, sid, r)
                except PlanInvalid as e:
                    out[sid] = {"status": "invalid", "version": self.latest(sid)[0], "error": str(e)[:200]}
                except Exception as e:  # noqa: BLE001 - one student's failure must not stop the others
                    out[sid] = {"status": "failed", "version": None, "error": f"{type(e).__name__}: {str(e)[:160]}"}
        return out

    def admin_set_profile(self, sid: str, changes: dict) -> dict:
        """Change a profile field (goal_id, weekly_hours_available, year, self_declared_skills), re-plan with T7.
        If the new profile can't be planned, the old one is put back and PlanInvalid is raised."""
        with self.lock:
            old = self.store.profile(sid)
            new = StudentProfile(**{**old.model_dump(), **changes})  # validates types and ranges
            if new.goal_id not in self.buddy.kg.goals:
                raise KeyError(new.goal_id)
            moved = "year" in changes and (old.current_semester + 1) // 2 != new.year
            replay = "self_declared_skills" in changes
            if moved:  # the planner works on the semester: a year edit moves her to that year's first semester
                new = new.model_copy(update={"current_semester": min(2 * new.year - 1, new.last_semester),
                                             "registered_courses": []})
            if "current_semester" in changes and new.current_semester != old.current_semester:
                # A forward lab jump simulates completions from the plan. It has no course grades.
                # A backward jump only moves the semester pointer.
                done = dict(old.completed_courses)
                if new.current_semester > old.current_semester:
                    _, plan = self.latest(sid)
                    simulated = set(old.simulated_completed_courses)
                    for s in range(old.current_semester, new.current_semester):
                        for c in plan.get("semesters", {}).get(str(s), []):
                            if c not in done:
                                done[c] = R.UNKNOWN_GRADE
                                simulated.add(c)
                    new = new.model_copy(update={"simulated_completed_courses": sorted(simulated)})
                    replay = replay or done != old.completed_courses
                new = new.model_copy(update={"completed_courses": done, "registered_courses": [],
                                             "year": (new.current_semester + 1) // 2})
                moved = True
            if "remaining_open_electives" in changes:
                problem = macro.open_elective_problem(new, self.buddy.kg)
                if problem:
                    raise PlanInvalid(problem)
            self.store.update_profile(new)
            if replay:
                self.store.replay(sid)  # priors come from the profile
            reason = self._edit_reason(old, new, changes)
            res = self.admin_replan([sid], reason)[sid]
            if res["status"] in ("invalid", "failed"):
                self.store.update_profile(old)
                self.store.replay(sid)
                raise PlanInvalid(res.get("error") or "the plan could not be rebuilt")
            if moved:
                self.buddy.register(sid)  # fix the new semester's courses as her registration
            keys = list(dict.fromkeys(list(changes) + (["current_semester", "year"] if moved else [])))
            return {"before": {k: getattr(old, k) for k in keys}, "after": {k: getattr(new, k) for k in keys},
                    "replan": res}

    def _edit_reason(self, old: StudentProfile, new: StudentProfile, changes: dict) -> str:
        """An admin edit in plain words, naming what changed from what to what (no model call)."""
        def num(x) -> str:
            return f"{x:g}" if isinstance(x, (int, float)) else str(x)

        def goal(g: str) -> str:
            return self.buddy.kg.goals[g].name if g in self.buddy.kg.goals else (g or "no goal")

        parts = []
        for k in changes:
            if k == "cgpa_known" or getattr(old, k) == getattr(new, k):
                continue
            if k == "weekly_hours_available":
                parts.append(f"weekly study time from {num(old.weekly_hours_available)} to "
                             f"{num(new.weekly_hours_available)} hours")
            elif k == "goal_id":
                parts.append(f"the goal from {goal(old.goal_id)} to {goal(new.goal_id)}")
            elif k == "cgpa":
                parts.append(f"the CGPA from {num(old.cgpa) if old.cgpa_known else 'not given'} to {num(new.cgpa)}")
            elif k in ("current_semester", "year"):
                parts.append(f"the {k.replace('current_', '')} from {getattr(old, k)} to {getattr(new, k)}")
            elif k == "remaining_open_electives":
                parts.append(f"open elective slots left from {old.remaining_open_electives} to "
                             f"{new.remaining_open_electives}")
            elif k == "preferred_modalities":
                parts.append(f"how she learns from {', '.join(old.preferred_modalities)} to "
                             f"{', '.join(new.preferred_modalities)}")
            elif k == "self_declared_skills":
                parts.append(f"the skills she claims ({len(new.self_declared_skills)} topics)")
            else:
                parts.append(k.replace("_", " "))
        return "an admin changed " + "; ".join(parts) if parts else "an admin edited the profile"

    def graphs(self) -> list:
        """The graph objects in play. After a reset the planner (buddy.kg, store.kg) holds a fresh copy of the seed
        while `self.kg` still points at the old one, so an edit has to reach both to take effect."""
        return [self.kg] + ([self.buddy.kg] if self.buddy.kg is not self.kg else [])

    def admin_set_course(self, code: str, title: str | None = None, credits: float | None = None) -> dict:
        """Change a course's name and credits in the in-memory catalogue (the caller has written Postgres)."""
        with self.lock:
            c = self.buddy.kg.courses[code]
            before = {"name": c.title, "credits": c.credits}
            for g in self.graphs():
                if code in g.courses:
                    if title is not None:
                        g.courses[code].title = title
                    if credits is not None:
                        g.courses[code].credits = float(credits)
            c = self.buddy.kg.courses[code]
            self.store.log_admin("edit_course", {"code": code, "name": c.title, "credits": c.credits})
            return {"before": before, "after": {"name": c.title, "credits": c.credits}}

    def students_planning(self, code: str) -> list[str]:
        """Students whose latest plan, completed courses or registered courses name this course code."""
        out = []
        for sid in self.student_ids:
            p = self.store.profile(sid)
            latest = self.store.latest_plan(sid)
            if code in p.completed_courses or code in p.registered_courses or (
                    latest and f'"{code}"' in str(latest[1]).replace("'", '"')):
                out.append(sid)
        return out

    def admin_retire_question(self, qid: str, retired: bool, stash: list[dict] | None = None) -> list[dict]:
        """Take every item that wraps this question out of the catalogue, or put them back from `stash`.
        Returns the removed items as plain dicts, so they can be stored and restored."""
        from dataclasses import asdict

        from experiments.prototype_1_3.graph import Resource

        with self.lock:
            if retired:
                gone: dict[str, dict] = {}
                for g in self.graphs():
                    for r in [r for r in g.resources.values() if self.wraps(r.id, qid)]:
                        gone[r.id] = asdict(g.resources.pop(r.id))
                return list(gone.values())
            for g in self.graphs():
                for d in stash or []:
                    g.resources[d["id"]] = Resource(**d)
            return stash or []

    @staticmethod
    def wraps(item_id: str, qid: str) -> bool:
        return item_id.startswith(("quiz_", "ex_")) and item_id.split("_", 1)[1].rsplit("__", 1)[0] == qid


def _read_profile(root: Path, sid: str) -> dict:
    """The visible profile only (realdata.read_student also opens the hidden truth, which the app must not read)."""
    return R.read_visible_student(sid, root)


def _log_admin(w: "World", sid: str, out: dict) -> None:
    """Part 4 §4.7.3: an admin edit that re-planned a student gets a change-log row (shown, not reversible)."""
    try:
        from prototype.api import planlog

        planlog.record(w, sid, out, origin="admin", kind="admin", control="log_only")
    except Exception:  # noqa: BLE001 - the log never blocks an admin edit
        pass


def _plain(out: dict) -> dict:
    d = out.get("delta")
    return {**out, "delta": d.model_dump() if hasattr(d, "model_dump") else d}


_world: World | None = None
_world_lock = threading.Lock()


def current_world() -> World | None:
    """Return the running engine without starting it or seeding its store."""
    return _world


def _bridge_graded(w, sid: str, micro: str, graded: list[dict], source: str) -> None:
    """Send graded block answers to the core loop. Never raises (the grade is already saved)."""
    try:
        from prototype.api import core_loop_runtime as cl

        if not cl.enabled():
            return
        for g in graded:
            iid = g["item"]["id"]
            qid = kg_read.question_id(iid)
            cl.bridge(w, sid, micro, qid, source=source, correct=bool(g["correct"]), hints=max(0, int(g.get("attempts", 1)) - 1),
                      seconds=float(g.get("minutes") or 0) * 60 or None, key=cl.digest(iid, g.get("attempts"), g.get("minutes")))
    except Exception:  # noqa: BLE001
        log.warning("core loop: could not bridge %s answers", source, exc_info=True)


def _core_loop_overlay(student_id: str, states: dict) -> dict:
    """CoreLoop (experiments/core_loop_final) is the live learning engine: every planning read sees its proof and
    review dates on the topics it has seen (core_loop_runtime.overlay). Off while the world is being built or reset."""
    w = _world
    if w is None or getattr(w, "resetting", False):
        return states
    from prototype.api import core_loop_runtime

    if not core_loop_runtime.enabled():
        return states
    return core_loop_runtime.overlay(w, student_id, states)


def world() -> World:
    global _world
    with _world_lock:
        if _world is None:
            _world = World()
        return _world
