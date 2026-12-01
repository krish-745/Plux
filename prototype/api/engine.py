"""The seam over tech-2's engine (experiments/prototype_1): one Buddy, one Store, one clock per student.

Everything here mirrors how the engine's own runs drive it (full_run.py, real_run.py):
- the world is real_run.make_world() on the CSE graph, with belief variant V7 installed for the process;
- the D019 preset (trusted fast-K proof, D017's wheel-spin and review ladder, one re-plan per block);
- answers become EvidenceEvents the way real_run.run_student builds them.
The Buddy is built with llm=None, so a re-plan never waits on a model (NFR-01). The model words the change later,
in explain.py, through the LiteLLM wrapper.
"""

from __future__ import annotations

import random
import sqlite3
import threading
from contextlib import ExitStack
from pathlib import Path

from experiments.prototype_1 import kt_variants as V
from experiments.prototype_1 import realdata as R
from experiments.prototype_1 import settings as engine_settings
from experiments.prototype_1.event_store import TABLES, Store
from experiments.prototype_1.orchestrator import Buddy, PlanInvalid
from experiments.prototype_1.real_run import ACTIVITY_SIGNAL, DAYS_PER_WEEK, make_world
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import AssessmentProof, Calibration, EvidenceEvent, StudentProfile

from prototype.api import db, kg_read, pg_graph
from prototype.api.config import get_p1_settings

BELIEF_VARIANT = "V7_floor_decay"  # the variant tech-2's full runs use
PROOF_TRUST = {"machine-checked", "person-checked", "calibrated"}
PROOF_STATE_VERSION = 1
DEMO = ("S028", "S026", "S013")  # software engineer, AI engineer, designer (no topic map)


class _ThreadConn:
    """A sqlite3 connection per thread on one file (WAL), so the API's worker threads can share the Store.
    Engine writes are still serialised by World.lock."""

    def __init__(self, path: Path) -> None:
        self.path = str(path)
        self._local = threading.local()

    def _conn(self) -> sqlite3.Connection:
        c = getattr(self._local, "c", None)
        if c is None:
            c = self._local.c = sqlite3.connect(self.path, timeout=30)
            c.execute("PRAGMA journal_mode=WAL")
        return c

    def __getattr__(self, name):
        return getattr(self._conn(), name)


class P1Store(Store):
    """The engine's Store drops its tables whenever it is built. Keep them when the file already has a run,
    so a restart doesn't wipe the students' history. reset_all() still drops and rebuilds, as the engine means."""

    def __init__(self, kg, calib, path):
        self._gen: dict[str, int] = {}  # V8 latency: bumped on every belief write; keys the caches below
        self._raw_cache: dict[str, tuple] = {}
        self._plan_cache: dict[str, tuple] = {}
        self._keep = True
        super().__init__(kg, calib, path)
        self._keep = False
        self.db.close()
        self.db = _ThreadConn(Path(path))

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
        from experiments.prototype_1 import kt_engine as kt

        if self.now_days is None:
            return self.states(student_id)
        key = (self._gen.get(student_id, 0), self.now_days, id(kt.project_state_at))
        hit = self._plan_cache.get(student_id)
        if hit is None or hit[0] != key:
            raw = self.states(student_id)
            hit = (key, {k: kt.project_state_at(v, self.now_days, self.calib) for k, v in raw.items()})
            self._plan_cache[student_id] = hit
        return dict(hit[1])

    # ---- S6: answers on a flagged generated question are held out of the evidence (flags.py) ----

    def _held(self, sid: str) -> set[str]:
        from prototype.api import flags

        return flags.held_questions(sid)

    def _rebuild(self, sid: str, skip: set[str]) -> dict:
        states = self.priors(self.profile(sid))
        for e in self.events(sid):
            if skip and kg_read.question_id(e.item_id) in skip:
                continue
            states[e.node_id] = self._apply(states[e.node_id], e, self.calib)
        return states

    def replay(self, student_id: str) -> dict:
        """The engine's replay, minus held answers, plus one guard: a topic with a held answer is Proven only if it
        is Proven with the held answers counted too, so flagging a miss can't earn proof."""
        held = self._held(student_id)
        states = self._rebuild(student_id, held)
        if held:
            full = self._rebuild(student_id, set())
            for t in {e.node_id for e in self.events(student_id) if kg_read.question_id(e.item_id) in held}:
                if states[t].proficiency_demonstrated and not full[t].proficiency_demonstrated:
                    states[t] = states[t].model_copy(
                        update={"proficiency_demonstrated": False, "next_review_day": None, "review_k": 0})
        self._write_states(student_id, states)
        self.db.commit()
        return states

    def _assessment_proof(self, e: EvidenceEvent) -> AssessmentProof:
        question = kg_read.question_id(e.item_id)
        with db.cursor() as cur:
            cur.execute("SELECT trust, needs_figure FROM kg_questions WHERE id = %s", (question,))
            row = cur.fetchone()
            trust = row["trust"] if row else None
            key = kg_read.key_for(question) if trust in PROOF_TRUST else None
            eligible = bool(key and key[0].gradable and not row["needs_figure"])
            if not eligible:
                return AssessmentProof(question_id=question, trust=trust, eligible=False, strong=False, unseen=False)
            cur.execute(
                "SELECT EXISTS (SELECT 1 FROM p1_shown WHERE student_id = %s AND question_id = %s) AS revealed, "
                "MAX(data->>'rung') AS rung FROM p1_events WHERE student_id = %s AND kind = 'hint_given' "
                "AND data->>'item' = ANY(%s)",
                (e.student_id, question, e.student_id,
                 [question, f"quiz_{question}__{e.node_id}", f"ex_{question}__{e.node_id}"]),
            )
            exposure = cur.fetchone()
        prior_answers = self.db.execute(
            "SELECT json_extract(payload_json, '$.item_id'), json_extract(payload_json, '$.timestamp_days') "
            "FROM evidence_log WHERE student_id = ?",
            (e.student_id,),
        )
        seen_days = [day for item, day in prior_answers if item and kg_read.question_id(item) == question]
        revealed = exposure["revealed"] or exposure["rung"] == "3"
        unseen = not (exposure["rung"] or revealed or seen_days)
        this_week = e.timestamp_days // DAYS_PER_WEEK
        eligible = not revealed and not any(day is None or day // DAYS_PER_WEEK == this_week for day in seen_days)
        strong = (e.signal_type in {"diagnostic_quiz", "final_exam"} and e.attempts == 1
                  and unseen)
        return AssessmentProof(question_id=question, trust=trust, eligible=eligible, strong=strong, unseen=unseen)

    def append_event(self, e):
        if (engine_settings.ACTIVE["proof_rule"] == "trusted_fast_elo" and e.proof is None
                and e.item_id and e.signal_type != "module_completion"):
            e = e.model_copy(update={"proof": self._assessment_proof(e)})
        e, prev, new = super().append_event(e)
        if self._held(e.student_id):  # a held answer must not move beliefs; rebuild so the next answer builds on that
            new = self.replay(e.student_id)[e.node_id]
        return e, prev, new

    def _create(self) -> None:
        self.forget_cached()  # a reset drops and rebuilds every table
        if self._keep:
            have = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if set(TABLES) <= have:
                return
        super()._create()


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
        s.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = Path(s.data_dir) / "engine.sqlite"
        self.store = P1Store(self.kg, Calibration(), path=self.path)
        self.buddy = Buddy(self.store, rules=dict(REAL_RULES), llm=None)
        # Seed students: the synthetic profiles in git (evals/students, stream 2). Only the visible profile is read;
        # the hidden truth next to it is for the eval harness and never enters the app.
        root = s.students_dir
        ids = list(s.students) if s.students else R.student_ids(root)
        # the three walk-through students first (README), then the rest in id order
        self.seed_ids = sorted(ids, key=lambda x: (DEMO.index(x) if x in DEMO else len(DEMO), x))
        self.raw = {sid: _read_profile(root, sid) for sid in self.seed_ids}
        self.profiles = {sid: R.profile_dict(p, self.kg, self.c2l) for sid, p in self.raw.items()}
        # A student past semester 1 with courses on record but none mapped means the course-code map is missing:
        # every earlier course would turn into a backlog and squeeze the programme out of the plan. Fail loudly.
        lost = [sid for sid, p in self.raw.items()
                if p["semester"] > 1 and p["courses_completed"] and not self.profiles[sid]["completed_courses"]]
        if lost:
            raise RuntimeError(f"completed courses did not map to the graph for {lost[:5]}...: build "
                               "experiments/prototype_1/data/real/course_alias.json (python -m "
                               "experiments.prototype_1.course_alias) and rebuild the image")
        self._event_id = 0
        self.resetting = False
        if not self._has_students():
            self.reset()
        else:
            self._event_id = self._max_event_id()
        if s.preset == "d019":
            self._upgrade_proof_states()

    def _upgrade_proof_states(self) -> None:
        """Replay derived states once. Legacy evidence stays available for practice without assumed trust."""
        from experiments.prototype_1 import triggers

        if self.store.db.execute("PRAGMA user_version").fetchone()[0] >= PROOF_STATE_VERSION:
            return
        students = self.store.db.execute(
            "SELECT DISTINCT evidence_log.student_id FROM evidence_log JOIN students USING (student_id) "
            "ORDER BY evidence_log.student_id"
        ).fetchall()
        for (sid,) in students:
            self._at(sid)
            self.store.replay(sid)
            if self.store.latest_plan(sid) is not None:
                self.buddy._replan_macro(sid, triggers.T7, "replayed evidence under the D019 proof rule")
        self.store.db.execute(f"PRAGMA user_version = {PROOF_STATE_VERSION}")
        self.store.db.commit()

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

    def add_student(self, profile: dict, diagnostic: list[dict]) -> int:
        """A student who joined through onboarding: store the profile, write the onboarding check's graded answers
        as evidence (diagnostic_quiz, before the first plan, so the plan already uses them), then the first plan.

        diagnostic: [{item_id, micro, correct, minutes}], in the order asked. Returns the first plan's version."""
        with self.lock:
            p = StudentProfile(**profile)
            if p.student_id in self.raw or p.student_id in set(self._joined()):
                raise ValueError(f"{p.student_id} already exists")
            self.set_clock(p.student_id, 0.0)
            self._at(p.student_id)
            self.store.add_student(p)
            self.store.db.commit()
            for k, a in enumerate(diagnostic):
                self.store.append_event(EvidenceEvent(
                    event_id=0, student_id=p.student_id, node_id=a["micro"], item_id=a["item_id"],
                    signal_type="diagnostic_quiz", raw_score=100.0 if a["correct"] else 0.0, attempts=1,
                    time_spent_mins=max(0.0, float(a.get("minutes") or 0.0)),
                    expected_time_mins=float(a.get("expected_minutes") or 5.0), timestamp_days=0.001 * (k + 1)))
            if diagnostic:
                self.set_clock(p.student_id, 0.001 * (len(diagnostic) + 1))
                self._at(p.student_id)
            self.buddy.initial_plan(p.student_id)
            return self.latest(p.student_id)[0]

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
        # the engine's reset builds a fresh graph for the planner and the store; point the world at that same one,
        # so the screens, the admin console and the planner never read two different graphs after a reset
        self.kg = self.buddy.kg
        index_resources(self.kg)  # V8 latency
        db.reset_p1_tables()
        self._event_id = 0
        for sid in self.seed_ids:
            self.set_clock(sid, 0.0)
            self._at(sid)
            self.buddy.initial_plan(sid)

    def clock(self, sid: str) -> float:
        with db.cursor() as cur:
            cur.execute("SELECT now_days FROM p1_clock WHERE student_id=%s", (sid,))
            r = cur.fetchone()
        return float(r["now_days"]) if r else 0.0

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
        r = self.store.latest_plan(sid)
        if r is None:
            raise KeyError(sid)
        return r

    def profile(self, sid: str):
        return self.store.profile(sid)

    def states(self, sid: str):
        with self.lock:
            self._at(sid)
            return self.store.planning_states(sid)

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
            self.set_clock(sid, now + 0.01 * (len(events) + 1))
            try:
                out = self.buddy.process_events(events)
            except PlanInvalid as e:
                return {"changed": False, "version": self.latest(sid)[0], "triggers": ["PLAN_INVALID"],
                        "delta": None, "invalid": str(e)}
            return _plain(out)

    def submit_block(self, sid: str, micro: str, graded: list[dict]) -> dict:
        """graded: [{item, correct: bool, attempts, minutes}] for one topic. One re-plan for the block."""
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

    def simulate_week(self, sid: str, quality: str, seed: int = 0) -> dict:
        """Answer this week's items as a strong or weak student would (PS section 7), then move the clock a week.
        The simulator's own logic, with a fixed seed so a rerun gives the same answers."""
        p_right = {"strong": 0.9, "weak": 0.25}.get(quality, 0.6)
        with self.lock:
            v0, plan = self.latest(sid)
            rng = random.Random(f"{sid}-{v0}-{quality}-{seed}")
            items = [(b["micro"], it) for b in plan["week"]["blocks"] for it in b["items"]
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

    def admin_edit_score(self, sid: str, event_id: int, score: float) -> dict:
        with self.lock:
            self._at(sid)
            return _plain(self.buddy.admin_edit_score(sid, event_id, score))

    # ---- p1.1 C1: admin edits that take effect (PS 6.1). New methods only; nothing above changes. ----

    def admin_replan(self, sids: list[str], reason: str) -> dict[str, dict]:
        """Re-plan each student with the T7 admin-edit reason. {sid: {status, version, error}}: status is replanned
        (a new version), unchanged (checked, same plan), invalid (the new plan failed our checks, the old one stays)
        or failed. Never raises for one student."""
        from experiments.prototype_1 import triggers

        out: dict[str, dict] = {}
        with self.lock:
            for sid in sids:
                try:
                    self._at(sid)
                    r = self.buddy._replan_macro(sid, triggers.T7, reason)
                    out[sid] = {"status": "replanned" if r.get("changed") else "unchanged", "version": r["version"]}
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
            if moved:  # the planner works on the semester: a year edit moves her to that year's first semester
                new = new.model_copy(update={"current_semester": min(2 * new.year - 1, new.last_semester),
                                             "registered_courses": []})
            self.store.update_profile(new)
            if "self_declared_skills" in changes:
                self.store.replay(sid)  # priors come from the profile
            reason = "admin edited the profile: " + ", ".join(sorted(changes))
            if changes.keys() == {"weekly_hours_available"}:
                old_hours = str(old.weekly_hours_available).removesuffix(".0")
                new_hours = str(new.weekly_hours_available).removesuffix(".0")
                reason = f"an admin changed weekly study time from {old_hours} to {new_hours} hours"
            res = self.admin_replan([sid], reason)[sid]
            if res["status"] in ("invalid", "failed"):
                self.store.update_profile(old)
                self.store.replay(sid)
                raise PlanInvalid(res.get("error") or "the plan could not be rebuilt")
            if moved:
                self.buddy.register(sid)  # fix the new semester's courses as her registration
            keys = list(changes) + (["current_semester"] if moved else [])
            return {"before": {k: getattr(old, k) for k in keys}, "after": {k: getattr(new, k) for k in keys},
                    "replan": res}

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

        from experiments.prototype_1.graph import Resource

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
    sub = "named" if sid.startswith("N") else "profiles"
    return R.load_yaml(root / sub / f"{sid}.yaml")


def _plain(out: dict) -> dict:
    d = out.get("delta")
    return {**out, "delta": d.model_dump() if hasattr(d, "model_dump") else d}


_world: World | None = None
_world_lock = threading.Lock()


def world() -> World:
    global _world
    with _world_lock:
        if _world is None:
            _world = World()
        return _world
