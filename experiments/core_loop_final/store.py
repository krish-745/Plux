"""Persistence for the core loop. PgStore is the real one (psycopg 3, DATABASE_URL, tables in schema.sql);
MemoryStore has the same methods and is used by the simulator and the fast tests. Nothing else touches storage.
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from engine.fsrs import DEFAULT_WEIGHTS

from .config import ENGINE_VERSION
from .core import Item, ItemParams, SkillState, Versions
from .items import ItemConfig, to_b
from .models import LearnerGlobal, SkillModel, load_lkt_weights

SCHEMA = Path(__file__).with_name("schema.sql")


def _iso(v):
    return v.isoformat() if isinstance(v, datetime) else v


def _skill_from(row: dict) -> SkillState:
    return SkillState(learner_id=row["learner_id"], skill_id=row["skill_id"], status=row["status"],
                      retention=row["retention"], pending=row["pending"], stage=row["stage"],
                      model=SkillModel(**row["model"]), mastery=row["mastery"], card=[tuple(x) for x in row["card"]],
                      seen=dict(row["seen"]), clean_calibrated=row["clean_calibrated"], lapses=row["lapses"],
                      proven_at=_iso(row["proven_at"]), last_at=_iso(row["last_at"]))


# ================================================================================================ memory
class MemoryStore:
    def __init__(self):
        self.items: dict[str, Item] = {}
        self.seed_b: dict[str, float] = {}
        self.item_versions: list[dict] = []  # {"version", "params": {id: (b, var, n, calibrated, through)}, meta}
        self.fsrs: list[dict] = []
        self.lkt: list[dict] = []
        self.gate: list[dict] = []
        self.learners: dict[str, LearnerGlobal] = {}
        self.skills: dict[tuple[str, str], dict] = {}
        self.log: list[dict] = []
        self.jobs: list[dict] = []
        self._events: set[str] = set()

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
            self.fsrs.append({"version": 1, "weights": tuple(DEFAULT_WEIGHTS), "meta": {"note": "FSRS-6 default"}})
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

    # nightly reads
    def calib_rows(self, watermarks: dict[str, int]) -> list[dict]:
        return [r for r in self.log if r["calib_ok"] and r["id"] > watermarks.get(r["item_id"], 0)]

    def cards(self) -> list[tuple[str, str, list]]:
        return [(lid, sid, r["card"]) for (lid, sid), r in sorted(self.skills.items())]

    def lkt_rows(self) -> list[dict]:
        return [r for r in self.log if r["first_correct"] is not None]

    def gate_pairs(self, since: datetime) -> list[dict]:
        return [r for r in self.log if r["first_correct"] is not None and r["item_calibrated"] and r["at"] >= since]

    def log_job(self, job: str, result: dict):
        self.jobs.append({"job": job, "result": result})


# ================================================================================================ postgres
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
        return self.conn.execute(sql, args).fetchall()

    def _one(self, sql, args=()):
        return self.conn.execute(sql, args).fetchone()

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
        if not self._active("cl_fsrs_params"):
            self.conn.execute("INSERT INTO cl_fsrs_params (active, weights, meta) VALUES (true, %s, %s)",
                              (list(DEFAULT_WEIGHTS), Jsonb({"note": "FSRS-6 default"})))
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
            " seen, clean_calibrated, lapses, proven_at, review_due_at, last_at, engine_version)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            " ON CONFLICT (learner_id, skill_id) DO UPDATE SET status=EXCLUDED.status, retention=EXCLUDED.retention,"
            " pending=EXCLUDED.pending, stage=EXCLUDED.stage, model=EXCLUDED.model, mastery=EXCLUDED.mastery,"
            " card=EXCLUDED.card, seen=EXCLUDED.seen, clean_calibrated=EXCLUDED.clean_calibrated,"
            " lapses=EXCLUDED.lapses, proven_at=EXCLUDED.proven_at, review_due_at=EXCLUDED.review_due_at,"
            " last_at=EXCLUDED.last_at, engine_version=EXCLUDED.engine_version, updated_at=now()",
            (st.learner_id, st.skill_id, st.status, st.retention, st.pending, st.stage, Jsonb(st.model.to_dict()),
             Jsonb(st.mastery) if st.mastery else None, Jsonb([list(x) for x in st.card]), Jsonb(st.seen),
             st.clean_calibrated, st.lapses, st.proven_at, due_at, st.last_at, ENGINE_VERSION))

    def event_logged(self, event_id: str) -> bool:
        return self._one("SELECT 1 FROM cl_answer_log WHERE event_id=%s", (event_id,)) is not None

    def append_log(self, row: dict) -> int:
        cols = list(row) + ["engine_version"]
        vals = list(row.values()) + [ENGINE_VERSION]
        return self._one(f"INSERT INTO cl_answer_log ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
                         " RETURNING id", vals)["id"]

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
                       " ORDER BY id")

    def gate_pairs(self, since: datetime) -> list[dict]:
        return self._q("SELECT p_lkt, p_irt, first_correct FROM cl_answer_log WHERE first_correct IS NOT NULL"
                       " AND item_calibrated AND at >= %s", (since,))

    def log_job(self, job: str, result: dict):
        from psycopg.types.json import Jsonb

        self.conn.execute("INSERT INTO cl_job_run (job, result) VALUES (%s, %s)", (job, Jsonb(result)))
