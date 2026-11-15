"""The seam over tech-2's engine (experiments/prototype_1, unchanged): one Buddy, one Store, one clock per student.

Everything here mirrors how the engine's own runs drive it (full_run.py, real_run.py):
- the world is real_run.make_world() on the CSE graph, with belief variant V7 installed for the process;
- the D017 preset (proof rule, wheel-spin, review ladder, one re-plan per block);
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
from experiments.prototype_1.schemas import Calibration, EvidenceEvent

from prototype.api import db
from prototype.api.config import get_p1_settings

BELIEF_VARIANT = "V7_floor_decay"  # the variant tech-2's full runs use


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
        self._keep = True
        super().__init__(kg, calib, path)
        self._keep = False
        self.db.close()
        self.db = _ThreadConn(Path(path))

    def _create(self) -> None:
        if self._keep:
            have = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if set(TABLES) <= have:
                return
        super()._create()


class World:
    def __init__(self) -> None:
        s = get_p1_settings()
        self.lock = threading.RLock()
        self._stack = ExitStack()
        engine_settings.use(s.preset)
        self._stack.enter_context(V.installed(V.VARIANTS[BELIEF_VARIANT]))
        self.kg, self.c2l = make_world()
        s.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = Path(s.data_dir) / "engine.sqlite"
        self.store = P1Store(self.kg, Calibration(), path=self.path)
        self.buddy = Buddy(self.store, rules=dict(REAL_RULES), llm=None)
        self.student_ids = list(s.students)
        self.raw = {sid: R.read_student(sid) for sid in self.student_ids}
        self.profiles = {sid: R.profile_dict(p, self.kg, self.c2l) for sid, (p, _h) in self.raw.items()}
        # A student past semester 1 with courses on record but none mapped means the course-code map is missing:
        # every earlier course would turn into a backlog and squeeze the programme out of the plan. Fail loudly.
        lost = [sid for sid, (p, _h) in self.raw.items()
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

    # ---- state ----

    def _has_students(self) -> bool:
        rows = self.store.db.execute("SELECT student_id FROM students").fetchall()
        return {r[0] for r in rows} == set(self.student_ids)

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
        self.buddy.reset_all([self.profiles[s] for s in self.student_ids])
        db.reset_p1_tables()
        self._event_id = 0
        for sid in self.student_ids:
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
