"""The seam over tech-2's engine (experiments/prototype_1_3: 2.5's copy plus tech-2's 5.1 commits up to 967ccc89, i.e.
the i502 preset, per-course wheel-spin, compulsory courses and backlog recovery): one Buddy, one Store, one clock per
student.

Everything here mirrors how the engine's own runs drive it (full_run.py, real_run.py):
- the world is real_run.make_world() on the CSE graph, with belief variant V7 installed for the process;
- the preset from P1_PRESET, i502 by default (D017's picks plus I-502 #3, #4, #7);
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

from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3 import settings as engine_settings
from experiments.prototype_1_3.event_store import TABLES, Store
from experiments.prototype_1_3.orchestrator import Buddy, PlanInvalid
from experiments.prototype_1_3.real_run import ACTIVITY_SIGNAL, DAYS_PER_WEEK, make_world
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent, StudentProfile

from prototype.api import db, kg_read, pg_graph
from prototype.api.config import get_p1_settings

BELIEF_VARIANT = "V7_floor_decay"  # the variant tech-2's full runs use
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


def _p2_unproven(p2: dict | None) -> dict | None:
    """The held-answer guard under P1_BELIEF=p2: the topic's prototype 2 state goes back to practising too, or the
    planner's view would read it as proven again."""
    if not p2:
        return p2
    return {**p2, "status": "practising", "due_at": None}


class P1Store(Store):
    """The engine's Store drops its tables whenever it is built. Keep them when the file already has a run,
    so a restart doesn't wipe the students' history. reset_all() still drops and rebuilds, as the engine means."""

    def __init__(self, kg, calib, path):
        self._gen: dict[str, int] = {}  # V8 latency: bumped on every belief write; keys the caches below
        self._raw_cache: dict[str, tuple] = {}
        self._plan_cache: dict[str, tuple] = {}
        self._keep = True
        self._belief = get_p1_settings().belief  # p2: prototype 2 drives mastery, Proven and due (mastery_p2.py)
        self._rebuilding: dict[str, dict] = {}  # sid -> the states a replay is building, for p2's starting guess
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
            hit = (key, super().states(student_id))
            self._raw_cache[student_id] = hit
        return dict(hit[1])

    def planning_states(self, student_id: str) -> dict:
        from experiments.prototype_1_3 import kt_engine as kt

        if self.now_days is None:
            return self.states(student_id)
        key = (self._gen.get(student_id, 0), self.now_days, id(kt.project_state_at))
        hit = self._plan_cache.get(student_id)
        if hit is None or hit[0] != key:
            raw = self.states(student_id)
            if self._belief == "p2":
                from prototype.api import mastery_p2

                b = mastery_p2.bridge()
                hit = (key, {k: b.project(v, self.now_days) if v.p2 else kt.project_state_at(v, self.now_days, self.calib)
                             for k, v in raw.items()})
            else:
                hit = (key, {k: kt.project_state_at(v, self.now_days, self.calib) for k, v in raw.items()})
            self._plan_cache[student_id] = hit
        return dict(hit[1])

    # ---- S6: answers on a flagged generated question are held out of the evidence (flags.py) ----

    def _held(self, sid: str) -> set[str]:
        from prototype.api import flags

        return flags.held_questions(sid)

    def _rebuild(self, sid: str, skip: set[str]) -> dict:
        states = self.priors(self.profile(sid))
        self._rebuilding[sid] = states
        try:
            for e in self.events(sid):
                if skip and kg_read.question_id(e.item_id) in skip:
                    continue
                states[e.node_id] = self._apply(states[e.node_id], e, self.calib)
        finally:
            self._rebuilding.pop(sid, None)
        return states

    def _apply(self, state, e, calib):
        """Every belief change, live or replayed. Under P1_BELIEF=p2 prototype 2 fills mastery, Proven and due after
        prototype 1's own update (mastery_p2.py); otherwise this is the engine's update unchanged."""
        new = Store._apply(state, e, calib)
        if self._belief != "p2":
            return new
        from prototype.api import mastery_p2

        sid = e.student_id
        others = self._rebuilding.get(sid)
        if others is None:
            others = self.states(sid)
        return mastery_p2.bridge().apply(state, new, e, self.profile(sid), others)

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
                        update={"proficiency_demonstrated": False, "next_review_day": None, "review_k": 0,
                                "p2": _p2_unproven(states[t].p2)})
        self._write_states(student_id, states)
        self.db.commit()
        return states

    def append_event(self, e):
        e, prev, new = super().append_event(e)
        if self._belief == "p2":
            from prototype.api import mastery_p2

            mastery_p2.bridge().log(e)  # live answers only: the nightly p2 jobs learn from this log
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
                               "experiments/prototype_1_3/data/real/course_alias.json (python -m "
                               "experiments.prototype_1_3.course_alias) and rebuild the image")
        self._event_id = 0
        self.resetting = False
        if not self._has_students():
            self.reset()
        else:
            self._event_id = self._max_event_id()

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
        if self.store._belief == "p2":
            from prototype.api import mastery_p2

            mastery_p2.bridge().forget_all()  # every timeline restarts at day 0: its old p2 log would replay out of order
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
                ev = self._event(sid, g["micro"], g["item"], 100.0 if g["correct"] else 0.0, 1, g["minutes"],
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

    # ---- Part 4 §4.3: one way to make a change, a dry run on a copy first, and throwaway copies ----

    # every p1_* table that holds a row per student; a copy's rows go from all of them
    COPY_TABLES = ("p1_clock", "p1_explanations", "p1_change_feedback", "p1_flag_events", "p1_events", "p1_shown",
                   "p1_turns", "p1_memory", "p1_flags", "p1_sessions", "p1_threads", "p1_session_notes",
                   "p1_memory_log", "p1_memory_tombstones", "p1_instructions", "p1_vectors", "p1_proposals",
                   "p1_plan_meta", "p1_nudges", "p1_tool_calls", "p1_spoken", "p1_voice_pending")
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

    def apply(self, sid: str, kind: str, payload: dict) -> dict:
        """Run one plan change. Returns the engine's result with valid=True, or {valid: False, blocked_by} when a
        rule refuses it (PlanInvalid, ValueError, KeyError). Nothing is half-applied: a refused change leaves the
        profile as it was."""
        from experiments.prototype_1_3 import triggers

        with self.lock:
            self._at(sid)
            p = self.profile(sid)
            before = p.model_copy(deep=True)
            try:
                if kind == "reject_course":
                    out = self.buddy.reject_course(sid, str(payload["code"]))
                elif kind == "restore_course":
                    out = self.buddy.restore_course(sid, str(payload["code"]))
                elif kind == "change_goal":
                    out = self.buddy.change_goal(sid, str(payload["goal_id"]))
                elif kind == "choose_option":
                    out = self.buddy.choose_option(sid, str(payload["choice"]), payload.get("topic"))
                elif kind == "clear_option":
                    out = self.buddy.clear_option(sid, str(payload["topic"]), payload.get("goal_id"))
                elif kind == "set_hours":
                    h = float(payload["hours_per_week"])
                    if not 1 <= h <= 40:
                        raise ValueError("weekly hours must be between 1 and 40")
                    old = p.weekly_hours_available
                    p.weekly_hours_available = h
                    self.store.update_profile(p)
                    out = self.buddy._replan_macro(sid, triggers.T5, f"weekly hours changed from {old:g} to {h:g}")
                else:
                    raise KeyError(f"unknown change {kind}")
            except (PlanInvalid, ValueError, KeyError) as e:
                self.store.update_profile(before)  # a refused change leaves no trace on the profile
                msg = e.args[0] if e.args else type(e).__name__
                return {"valid": False, "blocked_by": str(msg), "changed": False}
            return {**_plain(out), "valid": True}

    def preview(self, sid: str, kind: str, payload: dict) -> dict:
        """The dry run (Part 4 §4.3): the change on a copy of the student. {valid, blocked_by?, nearest?, delta,
        version_from}. The live student is never touched. Cached for the life of the plan version."""
        import json as _json

        v = self.latest(sid)[0]
        key = (sid, v, kind, _json.dumps(payload, sort_keys=True, default=str))
        cache = self.__dict__.setdefault("_previews", {})
        if key in cache:
            return cache[key]
        with self.lock:
            cid = self.copy(sid, "pv")
            try:
                out = self.apply(cid, kind, payload)
                res = {"valid": out["valid"], "version_from": v, "delta": out.get("delta"),
                       "changed": out.get("changed", False), "blocked_by": out.get("blocked_by")}
                if not out["valid"] and kind == "reject_course":
                    try:
                        offers = self.buddy.options(cid)
                        res["nearest"] = sorted(offers)[:1] or None
                    except Exception:  # noqa: BLE001
                        res["nearest"] = None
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
            if moved:  # the planner works on the semester: a year edit moves her to that year's first semester
                new = new.model_copy(update={"current_semester": min(2 * new.year - 1, new.last_semester),
                                             "registered_courses": []})
            self.store.update_profile(new)
            if "self_declared_skills" in changes:
                self.store.replay(sid)  # priors come from the profile
            res = self.admin_replan([sid], "admin edited the profile: " + ", ".join(sorted(changes)))[sid]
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
    sub = "named" if sid.startswith("N") else "profiles"
    return R.load_yaml(root / sub / f"{sid}.yaml")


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


def world() -> World:
    global _world
    with _world_lock:
        if _world is None:
            _world = World()
        return _world
