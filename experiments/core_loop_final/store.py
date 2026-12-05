"""Persistence for the core loop. PgStore is the real one (psycopg 3, DATABASE_URL, tables in schema.sql);
MemoryStore has the same methods and is used by the simulator and the fast tests. Nothing else touches storage.
"""

from __future__ import annotations

import json
import os
import threading
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from pathlib import Path


from .config import ENGINE_VERSION
from .core import Item, ItemParams, SkillState, Versions
from .fsrs7 import DEFAULT_WEIGHTS, N_WEIGHTS
from .items import ItemConfig, to_b
from .models import LearnerGlobal, SkillModel, load_lkt_weights
from .resources import ResourceEvent

FSRS7_NOTE = "FSRS-7 default (fsrs-rs v7.0.0)"

SCHEMA = Path(__file__).with_name("schema.sql")


def _iso(v):
    return v.isoformat() if isinstance(v, datetime) else v


def _skill_from(row: dict) -> SkillState:
    return SkillState(learner_id=row["learner_id"], skill_id=row["skill_id"], status=row["status"],
                      retention=row["retention"], pending=row["pending"], stage=row["stage"],
                      model=SkillModel(**row["model"]), mastery=row["mastery"], card=[tuple(x) for x in row["card"]],
                      seen=dict(row["seen"]), clean_calibrated=row["clean_calibrated"], lapses=row["lapses"],
                      proven_at=_iso(row["proven_at"]), last_at=_iso(row["last_at"]),
                      recent=[(bool(r), float(s)) for r, s in row["recent"]],
                      episode_attempts=row["episode_attempts"], stuck=row["stuck"])


# ================================================================================================ memory
class MemoryStore:
    def __init__(self):
        self.items: dict[str, Item] = {}
        self.seed_b: dict[str, float] = {}
        self.item_versions: list[dict] = []  # {"version", "params": {id: (b, var, n, calibrated, through)}, meta}
        self.fsrs: list[dict] = []
        self._locks: dict[str, threading.Lock] = {}
        self.lkt: list[dict] = []
        self.gate: list[dict] = []
        self.learners: dict[str, LearnerGlobal] = {}
        self.skills: dict[tuple[str, str], dict] = {}
        self.log: list[dict] = []
        self.jobs: list[dict] = []
        self._events: set[str] = set()
        self.week_plans: dict[tuple[str, str], dict] = {}
        self.week_events: dict[tuple[str, str], dict] = {}
        self.availability_events: dict[tuple[str, str], dict] = {}
        self.week_sessions: dict[tuple[str, str], dict] = {}
        self._resource_events: dict[str, ResourceEvent] = {}  # by event_id
        self.exams: dict[str, dict[str, dict]] = {}  # learner_id -> exam_id -> row
        self.revision_targets: dict[str, dict] = {}  # learner_id -> {"target_grade", "updated_at"}

    def migrate(self):
        pass

    @contextmanager
    def transaction(self):
        yield self

    # items
    def register_items(self, items: list[Item], icfg: ItemConfig) -> int:
        n = 0
        for it in items:
            if it.id not in self.items:
                self.seed_b[it.id] = to_b(it.difficulty, icfg)
                n += 1
            self.items[it.id] = it
        return n

    def items_for_skill(self, skill_id: str) -> list[Item]:
        return sorted((it for it in self.items.values() if it.skill_id == skill_id), key=lambda it: it.id)

    def get_item(self, item_id: str) -> Item | None:
        return self.items.get(item_id)

    # versions
    def _ensure(self, icfg: ItemConfig):
        if not self.item_versions:
            self.item_versions.append({"version": 1, "params": {}, "meta": {"note": "seed"}})
        if not self.fsrs:
            self.fsrs.append({"version": 1, "weights": tuple(DEFAULT_WEIGHTS), "meta": {"note": FSRS7_NOTE}})
        if not self.lkt:
            self.lkt.append({"version": 1, "weights": load_lkt_weights(), "meta": {"note": "XES3G5M pooled"}})
        if not self.gate:
            self.gate.append({"version": 1, "irt_allowed": False, "meta": {"note": "LKT until evidence"}})

    def load_versions(self, icfg: ItemConfig) -> Versions:
        self._ensure(icfg)
        iv, fv, lv, gv = self.item_versions[-1], self.fsrs[-1], self.lkt[-1], self.gate[-1]
        items = {k: ItemParams(b, var, n, cal) for k, (b, var, n, cal, _) in iv["params"].items()}
        return Versions(items, iv["version"], fv["weights"], fv["version"], lv["weights"], lv["version"],
                        gv["irt_allowed"], gv["version"])

    def item_param_rows(self) -> dict[str, tuple]:
        return dict(self.item_versions[-1]["params"]) if self.item_versions else {}

    def adopt_items(self, params: dict[str, tuple], meta: dict) -> int:
        v = len(self.item_versions) + 1
        self.item_versions.append({"version": v, "params": dict(params), "meta": meta})
        return v

    def adopt_fsrs(self, weights, meta) -> int:
        self.fsrs.append({"version": len(self.fsrs) + 1, "weights": tuple(weights), "meta": meta})
        return self.fsrs[-1]["version"]

    def adopt_lkt(self, weights, meta) -> int:
        self.lkt.append({"version": len(self.lkt) + 1, "weights": tuple(weights), "meta": meta})
        return self.lkt[-1]["version"]

    def adopt_gate(self, allowed: bool, meta) -> int:
        self.gate.append({"version": len(self.gate) + 1, "irt_allowed": allowed, "meta": meta})
        return self.gate[-1]["version"]

    # learner state
    def lock_learner(self, learner_id: str) -> LearnerGlobal:
        g = self.learners.get(learner_id)
        return LearnerGlobal(**asdict(g)) if g else LearnerGlobal()

    def read_learner(self, learner_id: str) -> LearnerGlobal:
        g = self.learners.get(learner_id)
        return LearnerGlobal(**asdict(g)) if g else LearnerGlobal()

    def save_learner(self, learner_id: str, g: LearnerGlobal):
        self.learners[learner_id] = LearnerGlobal(**asdict(g))

    def load_skill(self, learner_id: str, skill_id: str) -> SkillState | None:
        row = self.skills.get((learner_id, skill_id))
        return _skill_from(json.loads(json.dumps(row))) if row else None

    def load_skills(self, learner_id: str) -> list[SkillState]:
        rows = [r for (lid, _), r in sorted(self.skills.items()) if lid == learner_id]
        return [_skill_from(json.loads(json.dumps(r))) for r in rows]

    def save_skill(self, st: SkillState, due_at: datetime | None):
        d = asdict(st)
        d["review_due_at"] = due_at.isoformat() if due_at else None
        self.skills[(st.learner_id, st.skill_id)] = json.loads(json.dumps(d))

    def event_logged(self, event_id: str) -> bool:
        return event_id in self._events

    def append_log(self, row: dict) -> int:
        r = dict(row, id=len(self.log) + 1, engine_version=ENGINE_VERSION)
        self.log.append(r)
        self._events.add(row["event_id"])
        return r["id"]

    def log_resource_event(self, ev: ResourceEvent) -> bool:
        if ev.event_id in self._resource_events:
            return False
        self._resource_events[ev.event_id] = ev
        return True

    def resource_events(self, learner_id: str, skill_ids: list[str] | None = None) -> list[ResourceEvent]:
        out = [e for e in self._resource_events.values()
               if e.learner_id == learner_id and (skill_ids is None or e.skill_id in skill_ids)]
        return sorted(out, key=lambda e: (e.at, e.event_id))

    def skill_evidence(self, learner_id: str, skill_id: str) -> dict:
        rows = [r for r in self.log if r.get("learner_id") == learner_id and r.get("skill_id") == skill_id]
        clean = [r for r in rows if r.get("first_correct") is not None and not r.get("hints", 0)
                 and not r.get("revealed") and r.get("first_exposure")]
        return {"last_attempt_at": rows[-1].get("at") if rows else None,
                "independent_evidence": len(clean),
                "last_independent_at": clean[-1].get("at") if clean else None}

    def skill_evidence_many(self, learner_id: str, skill_ids) -> dict:
        wanted = set(skill_ids)
        rows = [r for r in self.log if r.get("learner_id") == learner_id and r.get("skill_id") in wanted]
        out = {}
        for skill_id in wanted:
            found = [r for r in rows if r["skill_id"] == skill_id]
            clean = [r for r in found if r.get("first_correct") is not None and not r.get("hints", 0)
                     and not r.get("revealed") and r.get("first_exposure")]
            out[skill_id] = {"last_attempt_at": found[-1].get("at") if found else None,
                             "independent_evidence": len(clean),
                             "last_independent_at": clean[-1].get("at") if clean else None}
        return out

    def answer_minutes(self, learner_id: str, start: datetime, end: datetime) -> int:
        ms = sum((r.get("active_ms") or 0) for r in self.log if r.get("learner_id") == learner_id
                 and start <= r.get("at") < end)
        return (ms + 59999) // 60000

    def answer_rows(self, learner_id: str) -> list[dict]:
        return sorted((r for r in self.log if r.get("learner_id") == learner_id), key=lambda r: r["at"])

    def get_week_plan(self, learner_id: str, week_start: str):
        return self.week_plans.get((learner_id, week_start))

    def get_week_event(self, learner_id: str, event_id: str):
        return self.week_events.get((learner_id, event_id))

    def lock_week_learner(self, learner_id: str):
        return None

    def save_availability(self, learner_id: str, event_id: str, effective_at: datetime,
                          weekly_minutes: int, day_overrides: dict):
        key = (learner_id, event_id)
        self.availability_events.setdefault(key, {"learner_id": learner_id, "event_id": event_id,
            "effective_at": effective_at.isoformat(), "weekly_minutes": weekly_minutes,
            "day_overrides": dict(day_overrides)})
        return self.availability_events[key]

    def latest_availability(self, learner_id: str, at: datetime):
        rows = [row for (lid, _), row in self.availability_events.items() if lid == learner_id
                and datetime.fromisoformat(row["effective_at"]) <= at]
        return max(rows, key=lambda row: datetime.fromisoformat(row["effective_at"])) if rows else None

    def save_week_sessions(self, learner_id: str, entries: list[dict]):
        for row in entries:
            self.week_sessions.setdefault((learner_id, row["event_id"]), dict(row))

    def load_week_sessions(self, learner_id: str, week_start: str) -> list[dict]:
        return sorted((row for (lid, _), row in self.week_sessions.items()
                       if lid == learner_id and row["week_start"] == week_start),
                      key=lambda row: (row.get("at", ""), row["event_id"]))

    def load_recent_week_sessions(self, learner_id: str, start: datetime, end: datetime) -> list[dict]:
        return sorted((row for (lid, _), row in self.week_sessions.items() if lid == learner_id
                       and row.get("at") and start <= datetime.fromisoformat(row["at"]) < end),
                      key=lambda row: (row.get("at", ""), row["event_id"]))

    def load_answer_sessions(self, learner_id: str, start: datetime, end: datetime) -> list[dict]:
        return [{"event_id": row["event_id"], "at": _iso(row["at"]), "type": "session_completed",
                 "actual_minutes": ((row.get("active_ms") or 0) + 59999) // 60000,
                 "skill_id": row.get("skill_id"), "mode": row.get("mode"),
                 "correct": row.get("first_correct")}
                for row in self.log if row.get("learner_id") == learner_id and start <= row.get("at") < end]

    def attach_week_event_result(self, learner_id: str, event_id: str, result: dict):
        row = self.week_events[(learner_id, event_id)]
        row["answer_and_replan"] = result

    def answer_event_ids(self, learner_id: str, event_ids) -> set[str]:
        wanted = set(event_ids)
        return {row["event_id"] for row in self.log
                if row.get("learner_id") == learner_id and row.get("event_id") in wanted}

    def save_week_plan(self, learner_id: str, week_start: str, event_id: str, row: dict):
        prior = self.week_events.get((learner_id, event_id))
        if prior:
            return prior
        self.week_plans[(learner_id, week_start)] = row
        self.week_events[(learner_id, event_id)] = row
        return row

    # nightly reads
    def calib_rows(self, watermarks: dict[str, int]) -> list[dict]:
        return [r for r in self.log if r["calib_ok"] and r["id"] > watermarks.get(r["item_id"], 0)]

    def cards(self) -> list[tuple[str, str, list]]:
        return [(lid, sid, r["card"]) for (lid, sid), r in sorted(self.skills.items())]

    def lkt_rows(self) -> list[dict]:
        return [r for r in self.log if r["first_correct"] is not None and not r.get("rapid_guess")]

    def gate_pairs(self, since: datetime) -> list[dict]:
        return [r for r in self.log if r["first_correct"] is not None and r["item_calibrated"] and r["at"] >= since
                and not r.get("rapid_guess")]

    def log_job(self, job: str, result: dict):
        self.jobs.append({"job": job, "result": result})

    def last_job_result(self, job: str) -> dict | None:
        return next((j["result"] for j in reversed(self.jobs) if j["job"] == job), None)

    def try_lock(self, name: str) -> bool:
        return self._locks.setdefault(name, threading.Lock()).acquire(blocking=False)

    def unlock(self, name: str) -> None:
        self._locks[name].release()


# ================================================================================================ postgres

    def save_exams(self, learner_id: str, exams: list[dict], updated_at: datetime) -> list[dict]:
        self.exams[learner_id] = {e["id"]: {"learner_id": learner_id, "exam_id": e["id"], "course_id": e["course_id"],
                                            "starts_at": e["starts_at"], "ends_at": e["ends_at"],
                                            "updated_at": updated_at} for e in exams}
        return self.load_exams(learner_id)

    def load_exams(self, learner_id: str) -> list[dict]:
        rows = [{"id": r["exam_id"], "course_id": r["course_id"], "starts_at": r["starts_at"], "ends_at": r["ends_at"]}
                for r in self.exams.get(learner_id, {}).values()]
        return sorted(rows, key=lambda r: (r["starts_at"], r["id"]))

    def save_revision_target(self, learner_id: str, target_grade: str, updated_at: datetime) -> None:
        self.revision_targets[learner_id] = {"target_grade": target_grade, "updated_at": updated_at}

    def load_revision_target(self, learner_id: str) -> str | None:
        row = self.revision_targets.get(learner_id)
        return row["target_grade"] if row else None


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        raise RuntimeError("DATABASE_URL must be a postgres URL")
    return url


def connect(url: str | None = None):
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(url or database_url(), row_factory=dict_row)


class PgStore:
    """All SQL lives here. Methods run inside the caller's transaction (`with store.transaction():`)."""

    def __init__(self, conn):
        self.conn = conn

    def migrate(self):
        self.conn.execute(SCHEMA.read_text())
        self.conn.commit()

    @contextmanager
    def transaction(self):
        with self.conn.transaction():
            yield self

    def _q(self, sql, args=()):
        from psycopg.rows import dict_row
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, args)
            return cur.fetchall()

    def _one(self, sql, args=()):
        from psycopg.rows import dict_row
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, args)
            return cur.fetchone()

    # items
    def register_items(self, items: list[Item], icfg: ItemConfig) -> int:
        n = 0
        for it in items:
            r = self._one(
                "INSERT INTO cl_item (item_id, skill_id, family, format, n_options, difficulty, split, expected_ms,"
                " seed_b) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                " ON CONFLICT (item_id) DO UPDATE SET skill_id=EXCLUDED.skill_id,"
                " family=EXCLUDED.family, format=EXCLUDED.format, n_options=EXCLUDED.n_options,"
                " difficulty=EXCLUDED.difficulty, split=EXCLUDED.split, expected_ms=EXCLUDED.expected_ms, active=true"
                " RETURNING (xmax = 0) AS inserted",
                (it.id, it.skill_id, it.family, it.format, it.n_options, it.difficulty, it.split, it.expected_ms,
                 to_b(it.difficulty, icfg)))
            n += bool(r["inserted"])
        return n

    @staticmethod
    def _item(r) -> Item:
        return Item(r["item_id"], r["skill_id"], r["family"], r["format"], r["n_options"], r["difficulty"],
                    r["split"], r["expected_ms"])

    def items_for_skill(self, skill_id: str) -> list[Item]:
        return [self._item(r) for r in self._q("SELECT * FROM cl_item WHERE skill_id=%s AND active ORDER BY item_id",
                                               (skill_id,))]

    def get_item(self, item_id: str) -> Item | None:
        r = self._one("SELECT * FROM cl_item WHERE item_id=%s", (item_id,))
        return self._item(r) if r else None

    # versions
    def _active(self, table):
        return self._one(f"SELECT * FROM {table} WHERE active")

    def _ensure(self):
        from psycopg.types.json import Jsonb

        if not self._active("cl_item_version"):
            self.conn.execute("INSERT INTO cl_item_version (active, meta) VALUES (true, %s)",
                              (Jsonb({"note": "seed"}),))
        fsrs = self._active("cl_fsrs_params")
        if not fsrs or len(fsrs["weights"]) != N_WEIGHTS:  # none yet, or FSRS-6 weights from before the switch
            if fsrs:
                self.conn.execute("UPDATE cl_fsrs_params SET active=false WHERE active")
            self.conn.execute("INSERT INTO cl_fsrs_params (active, weights, meta) VALUES (true, %s, %s)",
                              (list(DEFAULT_WEIGHTS), Jsonb({"note": FSRS7_NOTE})))
        if not self._active("cl_lkt_params"):
            self.conn.execute("INSERT INTO cl_lkt_params (active, weights, meta) VALUES (true, %s, %s)",
                              (list(load_lkt_weights()), Jsonb({"note": "XES3G5M pooled"})))
        if not self._active("cl_gate"):
            self.conn.execute("INSERT INTO cl_gate (active, irt_allowed, meta) VALUES (true, false, %s)",
                              (Jsonb({"note": "LKT until evidence"}),))

    def load_versions(self, icfg: ItemConfig) -> Versions:
        self._ensure()
        iv, fv, lv, gv = (self._active(t) for t in ("cl_item_version", "cl_fsrs_params", "cl_lkt_params", "cl_gate"))
        items = {r["item_id"]: ItemParams(r["b"], r["var"], r["n_answers"], r["calibrated"])
                 for r in self._q("SELECT * FROM cl_item_param WHERE version=%s", (iv["version"],))}
        return Versions(items, iv["version"], tuple(fv["weights"]), fv["version"], tuple(lv["weights"]), lv["version"],
                        gv["irt_allowed"], gv["version"])

    def item_param_rows(self) -> dict[str, tuple]:
        self._ensure()
        iv = self._active("cl_item_version")
        return {r["item_id"]: (r["b"], r["var"], r["n_answers"], r["calibrated"], r["through_log_id"])
                for r in self._q("SELECT * FROM cl_item_param WHERE version=%s", (iv["version"],))}

    def _adopt(self, table, cols, vals, meta):
        from psycopg.types.json import Jsonb

        self.conn.execute(f"UPDATE {table} SET active=false WHERE active")
        names = ", ".join(("active",) + cols + ("meta",))
        marks = ", ".join(["true"] + ["%s"] * (len(cols) + 1))
        return self._one(f"INSERT INTO {table} ({names}) VALUES ({marks}) RETURNING version",
                         tuple(vals) + (Jsonb(meta),))["version"]

    def adopt_items(self, params: dict[str, tuple], meta: dict) -> int:
        v = self._adopt("cl_item_version", (), (), meta)
        with self.conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO cl_item_param (version, item_id, b, var, n_answers, calibrated, through_log_id)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s)",
                [(v, k, b, var, n, cal, through) for k, (b, var, n, cal, through) in params.items()])
        return v

    def adopt_fsrs(self, weights, meta) -> int:
        return self._adopt("cl_fsrs_params", ("weights",), (list(weights),), meta)

    def adopt_lkt(self, weights, meta) -> int:
        return self._adopt("cl_lkt_params", ("weights",), (list(weights),), meta)

    def adopt_gate(self, allowed: bool, meta) -> int:
        return self._adopt("cl_gate", ("irt_allowed",), (allowed,), meta)

    # learner state
    def lock_learner(self, learner_id: str) -> LearnerGlobal:
        self.conn.execute("INSERT INTO cl_learner (learner_id) VALUES (%s) ON CONFLICT DO NOTHING", (learner_id,))
        r = self._one("SELECT * FROM cl_learner WHERE learner_id=%s FOR UPDATE", (learner_id,))
        return LearnerGlobal(r["wins"], r["fails"], r["trace"], r["n"], r["theta"])

    def read_learner(self, learner_id: str) -> LearnerGlobal:
        r = self._one("SELECT * FROM cl_learner WHERE learner_id=%s", (learner_id,))
        return LearnerGlobal(r["wins"], r["fails"], r["trace"], r["n"], r["theta"]) if r else LearnerGlobal()

    def save_learner(self, learner_id: str, g: LearnerGlobal):
        self.conn.execute("UPDATE cl_learner SET wins=%s, fails=%s, trace=%s, n=%s, theta=%s, updated_at=now()"
                          " WHERE learner_id=%s", (g.wins, g.fails, g.trace, g.n, g.theta, learner_id))

    def load_skill(self, learner_id: str, skill_id: str) -> SkillState | None:
        r = self._one("SELECT * FROM cl_skill_state WHERE learner_id=%s AND skill_id=%s", (learner_id, skill_id))
        return _skill_from(r) if r else None

    def load_skills(self, learner_id: str) -> list[SkillState]:
        return [_skill_from(r) for r in
                self._q("SELECT * FROM cl_skill_state WHERE learner_id=%s ORDER BY skill_id", (learner_id,))]

    def save_skill(self, st: SkillState, due_at: datetime | None):
        from psycopg.types.json import Jsonb

        self.conn.execute(
            "INSERT INTO cl_skill_state (learner_id, skill_id, status, retention, pending, stage, model, mastery, card,"
            " seen, clean_calibrated, lapses, proven_at, review_due_at, last_at, engine_version,"
            " recent, episode_attempts, stuck)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            " ON CONFLICT (learner_id, skill_id) DO UPDATE SET status=EXCLUDED.status, retention=EXCLUDED.retention,"
            " pending=EXCLUDED.pending, stage=EXCLUDED.stage, model=EXCLUDED.model, mastery=EXCLUDED.mastery,"
            " card=EXCLUDED.card, seen=EXCLUDED.seen, clean_calibrated=EXCLUDED.clean_calibrated,"
            " lapses=EXCLUDED.lapses, proven_at=EXCLUDED.proven_at, review_due_at=EXCLUDED.review_due_at,"
            " last_at=EXCLUDED.last_at, engine_version=EXCLUDED.engine_version, recent=EXCLUDED.recent,"
            " episode_attempts=EXCLUDED.episode_attempts, stuck=EXCLUDED.stuck, updated_at=now()",
            (st.learner_id, st.skill_id, st.status, st.retention, st.pending, st.stage, Jsonb(st.model.to_dict()),
             Jsonb(st.mastery) if st.mastery else None, Jsonb([list(x) for x in st.card]), Jsonb(st.seen),
             st.clean_calibrated, st.lapses, st.proven_at, due_at, st.last_at, ENGINE_VERSION,
             Jsonb([list(x) for x in st.recent]), st.episode_attempts, st.stuck))

    def event_logged(self, event_id: str) -> bool:
        return self._one("SELECT 1 FROM cl_answer_log WHERE event_id=%s", (event_id,)) is not None

    def append_log(self, row: dict) -> int:
        cols = list(row) + ["engine_version"]
        vals = list(row.values()) + [ENGINE_VERSION]
        return self._one(f"INSERT INTO cl_answer_log ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
                         " RETURNING id", vals)["id"]

    def log_resource_event(self, ev: ResourceEvent) -> bool:
        row = self._one("INSERT INTO cl_resource_event (event_id, learner_id, skill_id, resource_id, trigger, action, at)"
                        " VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (event_id) DO NOTHING RETURNING event_id",
                        (ev.event_id, ev.learner_id, ev.skill_id, ev.resource_id, ev.trigger, ev.action, ev.at))
        return row is not None

    def resource_events(self, learner_id: str, skill_ids: list[str] | None = None) -> list[ResourceEvent]:
        sql =("SELECT event_id, learner_id, skill_id, resource_id, trigger, action, at FROM cl_resource_event"
               " WHERE learner_id = %s")
        args: list = [learner_id]
        if skill_ids is not None:
            sql += " AND skill_id = ANY(%s)"
            args.append(list(skill_ids))
        sql += " ORDER BY at, event_id"
        return [ResourceEvent(**r) for r in self._q(sql, args)]

    def skill_evidence(self, learner_id: str, skill_id: str) -> dict:
        r = self._one(
            "SELECT count(*) FILTER (WHERE first_correct IS NOT NULL AND hints=0 AND NOT revealed AND first_exposure) AS n,"
            " max(at) AS last_at, max(at) FILTER (WHERE first_correct IS NOT NULL AND hints=0 AND NOT revealed"
            " AND first_exposure) AS last_independent_at FROM cl_answer_log WHERE learner_id=%s AND skill_id=%s",
            (learner_id, skill_id))
        return {"last_attempt_at": _iso(r["last_at"]), "independent_evidence": r["n"],
                "last_independent_at": _iso(r["last_independent_at"])}

    def skill_evidence_many(self, learner_id: str, skill_ids) -> dict:
        ids = sorted(set(skill_ids))
        if not ids:
            return {}
        rows = self._q("SELECT skill_id, count(*) FILTER (WHERE first_correct IS NOT NULL AND hints=0 AND NOT revealed"
                        " AND first_exposure) AS independent_evidence, max(at) AS last_attempt_at,"
                        " max(at) FILTER (WHERE first_correct IS NOT NULL AND hints=0 AND NOT revealed"
                        " AND first_exposure) AS last_independent_at FROM cl_answer_log"
                        " WHERE learner_id=%s AND skill_id=ANY(%s) GROUP BY skill_id", (learner_id, ids))
        values = {r["skill_id"]: {"last_attempt_at": _iso(r["last_attempt_at"]),
                  "independent_evidence": r["independent_evidence"],
                  "last_independent_at": _iso(r["last_independent_at"])} for r in rows}
        return {skill_id: values.get(skill_id, {"last_attempt_at": None, "independent_evidence": 0,
                                                "last_independent_at": None}) for skill_id in ids}

    def answer_minutes(self, learner_id: str, start: datetime, end: datetime) -> int:
        r = self._one("SELECT coalesce(sum(active_ms), 0) AS ms FROM cl_answer_log"
                      " WHERE learner_id=%s AND at >= %s AND at < %s", (learner_id, start, end))
        return (r["ms"] + 59999) // 60000

    def answer_rows(self, learner_id: str) -> list[dict]:
        return self._q("SELECT event_id,skill_id,item_id,at,mode,stage,first_correct,final_correct,hints,revealed,"
                       "active_ms,first_exposure FROM cl_answer_log WHERE learner_id=%s ORDER BY at,id", (learner_id,))

    def get_week_plan(self, learner_id: str, week_start: str):
        r = self._one("SELECT payload FROM cl_week_plan WHERE learner_id=%s AND week_start=%s",
                      (learner_id, week_start))
        return r["payload"] if r else None

    def get_week_event(self, learner_id: str, event_id: str):
        r = self._one("SELECT payload FROM cl_week_event WHERE learner_id=%s AND event_id=%s",
                      (learner_id, event_id))
        return r["payload"] if r else None

    def lock_week_learner(self, learner_id: str):
        # Transaction-scoped advisory lock serializes event checks, version increments and inserts.
        self.conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", ("cl-week:" + learner_id,))

    def save_availability(self, learner_id: str, event_id: str, effective_at: datetime,
                          weekly_minutes: int, day_overrides: dict):
        from psycopg.types.json import Jsonb
        self.conn.execute("INSERT INTO cl_week_availability (learner_id,event_id,effective_at,weekly_minutes,day_overrides)"
                          " VALUES (%s,%s,%s,%s,%s) ON CONFLICT (learner_id,event_id) DO NOTHING",
                          (learner_id, event_id, effective_at, weekly_minutes, Jsonb(day_overrides)))
        return self.latest_availability(learner_id, effective_at)

    def latest_availability(self, learner_id: str, at: datetime):
        return self._one("SELECT learner_id,event_id,effective_at,weekly_minutes,day_overrides"
                         " FROM cl_week_availability WHERE learner_id=%s AND effective_at<=%s"
                         " ORDER BY effective_at DESC,event_id DESC LIMIT 1", (learner_id, at))

    def save_week_sessions(self, learner_id: str, entries: list[dict]):
        from psycopg.types.json import Jsonb
        for row in entries:
            self.conn.execute("INSERT INTO cl_week_session_event (learner_id,event_id,week_start,at,event_type,payload)"
                              " VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (learner_id,event_id) DO NOTHING",
                              (learner_id, row["event_id"], row["week_start"], row.get("at"), row["type"], Jsonb(row)))

    def load_week_sessions(self, learner_id: str, week_start: str) -> list[dict]:
        return [row["payload"] for row in self._q("SELECT payload FROM cl_week_session_event"
                " WHERE learner_id=%s AND week_start=%s ORDER BY at,event_id", (learner_id, week_start))]

    def load_recent_week_sessions(self, learner_id: str, start: datetime, end: datetime) -> list[dict]:
        return [row["payload"] for row in self._q("SELECT payload FROM cl_week_session_event"
                " WHERE learner_id=%s AND at >= %s AND at < %s ORDER BY at,event_id",
                (learner_id, start, end))]

    def load_answer_sessions(self, learner_id: str, start: datetime, end: datetime) -> list[dict]:
        rows = self._q("SELECT event_id,at,active_ms,skill_id,mode,first_correct FROM cl_answer_log"
                       " WHERE learner_id=%s AND at >= %s AND at < %s ORDER BY at,event_id",
                       (learner_id, start, end))
        return [{"event_id": row["event_id"], "at": _iso(row["at"]), "type": "session_completed",
                 "actual_minutes": ((row["active_ms"] or 0) + 59999) // 60000,
                 "skill_id": row["skill_id"], "mode": row["mode"], "correct": row["first_correct"]}
                for row in rows]

    def answer_event_ids(self, learner_id: str, event_ids) -> set[str]:
        ids = sorted(set(event_ids))
        if not ids:
            return set()
        return {row["event_id"] for row in self._q("SELECT event_id FROM cl_answer_log WHERE learner_id=%s"
                " AND event_id=ANY(%s)", (learner_id, ids))}

    def attach_week_event_result(self, learner_id: str, event_id: str, result: dict):
        from psycopg.types.json import Jsonb
        self.conn.execute("UPDATE cl_week_event SET payload=payload || jsonb_build_object('answer_and_replan', %s)"
                          " WHERE learner_id=%s AND event_id=%s", (Jsonb(result), learner_id, event_id))

    def save_week_plan(self, learner_id: str, week_start: str, event_id: str, row: dict):
        from psycopg.types.json import Jsonb
        prior = self._one("SELECT payload FROM cl_week_event WHERE learner_id=%s AND event_id=%s FOR UPDATE",
                          (learner_id, event_id))
        if prior:
            return prior["payload"]
        self.conn.execute("INSERT INTO cl_week_plan (learner_id, week_start, version, payload) VALUES (%s,%s,%s,%s)"
                          " ON CONFLICT (learner_id, week_start) DO UPDATE SET version=EXCLUDED.version,"
                          " payload=EXCLUDED.payload, updated_at=now()",
                          (learner_id, week_start, row["version"], Jsonb(row)))
        self.conn.execute("INSERT INTO cl_week_event (learner_id,event_id,week_start,version,payload)"
                          " VALUES (%s,%s,%s,%s,%s)",
                          (learner_id, event_id, week_start, row["version"], Jsonb(row)))
        return row

    # nightly reads
    def calib_rows(self, watermarks: dict[str, int]) -> list[dict]:
        low = min(watermarks.values(), default=0)
        rows = self._q("SELECT id, item_id, theta_before, var_before, first_correct, c FROM cl_answer_log"
                       " WHERE calib_ok AND id > %s ORDER BY id", (low,))
        return [r for r in rows if r["id"] > watermarks.get(r["item_id"], 0)]

    def cards(self) -> list[tuple[str, str, list]]:
        return [(r["learner_id"], r["skill_id"], r["card"]) for r in
                self._q("SELECT learner_id, skill_id, card FROM cl_skill_state ORDER BY learner_id, skill_id")]

    def lkt_rows(self) -> list[dict]:
        return self._q("SELECT learner_id, x_lkt, first_correct, c FROM cl_answer_log WHERE first_correct IS NOT NULL"
                       " AND NOT rapid_guess ORDER BY id")

    def gate_pairs(self, since: datetime) -> list[dict]:
        return self._q("SELECT p_lkt, p_irt, first_correct FROM cl_answer_log WHERE first_correct IS NOT NULL"
                       " AND item_calibrated AND NOT rapid_guess AND at >= %s", (since,))

    def log_job(self, job: str, result: dict):
        from psycopg.types.json import Jsonb

        self.conn.execute("INSERT INTO cl_job_run (job, result) VALUES (%s, %s)", (job, Jsonb(result)))

    def last_job_result(self, job: str) -> dict | None:
        r = self._one("SELECT result FROM cl_job_run WHERE job = %s ORDER BY id DESC LIMIT 1", (job,))
        return r["result"] if r else None

    def try_lock(self, name: str) -> bool:
        """A session-level advisory lock, so one process across the whole deployment runs the batch."""
        with self.conn.transaction():
            return bool(self._one("SELECT pg_try_advisory_lock(hashtext(%s)) AS ok", (name,))["ok"])

    def unlock(self, name: str) -> None:
        with self.conn.transaction():
            self.conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (name,))

    def save_exams(self, learner_id: str, exams: list[dict], updated_at: datetime) -> list[dict]:
        self.conn.execute("DELETE FROM cl_exam WHERE learner_id=%s", (learner_id,))
        for e in exams:
            self.conn.execute("INSERT INTO cl_exam (learner_id,exam_id,course_id,starts_at,ends_at,updated_at)"
                              " VALUES (%s,%s,%s,%s,%s,%s)",
                              (learner_id, e["id"], e["course_id"], e["starts_at"], e["ends_at"], updated_at))
        return self.load_exams(learner_id)

    def load_exams(self, learner_id: str) -> list[dict]:
        return self._q("SELECT exam_id AS id,course_id,starts_at,ends_at FROM cl_exam WHERE learner_id=%s"
                       " ORDER BY starts_at, exam_id COLLATE \"C\"", (learner_id,))

    def save_revision_target(self, learner_id: str, target_grade: str, updated_at: datetime) -> None:
        self.conn.execute("INSERT INTO cl_revision_target (learner_id,target_grade,updated_at) VALUES (%s,%s,%s)"
                          " ON CONFLICT (learner_id) DO UPDATE SET target_grade=EXCLUDED.target_grade,"
                          " updated_at=EXCLUDED.updated_at", (learner_id, target_grade, updated_at))

    def load_revision_target(self, learner_id: str) -> str | None:
        r = self._one("SELECT target_grade FROM cl_revision_target WHERE learner_id=%s", (learner_id,))
        return r["target_grade"] if r else None
