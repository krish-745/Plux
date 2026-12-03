"""The pool (plan §3): the student never waits on a model.

- pick: the next item comes from verified items in code (no model call).
- prefetch: while the student works on item k, items k+1 for both outcomes are chosen (harder if right; easier or a
  prerequisite's if wrong).
- low watermark: under `low_watermark` unseen items for a skill × band, a background refill runs the full pipeline.
- fallbacks: pool → a PYQ tagged to the skill → the nearest prerequisite's item; each fallback is logged.
- difficulty is calibrated by code from real answers on the engine's scale (0..1, logit = Elo); the generator's band
  is only the prior. Mastery is not touched here: that is the engine's.

Works on Postgres (psycopg) and, for tests and the offline seed build, SQLite.
"""

from __future__ import annotations

import json
import math
import re
import threading
from collections.abc import Callable, Iterable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.qgen.config import DEFAULT, QgenConfig

MIGRATION = Path(__file__).resolve().parent / "migrations" / "001_question_candidates.sql"
BAND_PRIOR = {"easy": 0.3, "medium": 0.5, "hard": 0.7}
BAND_ORDER = ("easy", "medium", "hard")
ELO_K = 0.4
LIVE = ("verified", "reviewed")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def logit(p: float) -> float:
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


class Sql:
    """Write SQL once with %s and CAST(%s AS jsonb); SQLite gets ? and plain text."""

    def __init__(self, conn: Any) -> None:
        self.conn = conn
        self.sqlite = type(conn).__module__.startswith("sqlite3")
        self._lock = threading.RLock()

    def _q(self, sql: str) -> str:
        if not self.sqlite:
            return sql
        return re.sub(r"CAST\(%s AS jsonb\)", "?", sql).replace("%s", "?")

    def run(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute(self._q(sql), tuple(params))
            rows: list[dict] = []
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = [dict(zip(cols, r)) if not isinstance(r, dict) else dict(r) for r in cur.fetchall()]
            self.conn.commit()
            return rows

    def script(self, sql: str) -> None:
        with self._lock:
            if self.sqlite:
                self.conn.executescript(sql)
            else:
                self.conn.cursor().execute(sql)
            self.conn.commit()


def _j(v: Any) -> Any:
    return json.loads(v) if isinstance(v, str) else v


class Pool:
    def __init__(self, conn: Any, cfg: QgenConfig = DEFAULT) -> None:
        self.db = Sql(conn)
        self.cfg = cfg
        self.db.script(MIGRATION.read_text(encoding="utf-8"))

    # ---------------- writing ----------------
    def add(self, cand: Any) -> str | None:
        """Store any candidate, accepted or not: rejected ones keep their reason for the audit and G2 cases."""
        row = cand.to_row() if hasattr(cand, "to_row") else cand
        if not row.get("id"):
            self.event("discard", {"skill": row.get("skill"), "reasons": row.get("reasons")})
            return None
        self.db.run(
            """INSERT INTO question_candidates (id, skill, band, type, lane, status, stage, item, reasons, verdicts,
                   solver, checked_answer, provenance, usage, difficulty, created_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, CAST(%s AS jsonb), CAST(%s AS jsonb), CAST(%s AS jsonb),
                   CAST(%s AS jsonb), CAST(%s AS jsonb), CAST(%s AS jsonb), CAST(%s AS jsonb), %s, %s)
               ON CONFLICT (id) DO NOTHING""",
            (row["id"], row["skill"], row["band"], row["type"], row["lane"], row["status"], row.get("stage"),
             json.dumps(row.get("item")), json.dumps(row.get("reasons") or []), json.dumps(row.get("verdicts") or {}),
             json.dumps(row.get("solver") or {}), json.dumps(row.get("checked_answer")),
             json.dumps(row.get("provenance") or {}), json.dumps(row.get("usage") or {}),
             BAND_PRIOR.get(row["band"], 0.5), now()))
        return row["id"]

    def event(self, kind: str, detail: dict) -> None:
        self.db.run("INSERT INTO question_events (at, kind, detail) VALUES (%s, %s, CAST(%s AS jsonb))",
                    (now(), kind, json.dumps(detail, default=str)))

    def events(self, kind: str | None = None) -> list[dict]:
        rows = self.db.run("SELECT at, kind, detail FROM question_events" + (" WHERE kind = %s" if kind else "")
                           + " ORDER BY at", (kind,) if kind else ())
        return [{**r, "detail": _j(r["detail"])} for r in rows]

    # ---------------- reading ----------------
    def get(self, item_id: str) -> dict | None:
        rows = self.db.run("SELECT * FROM question_candidates WHERE id = %s", (item_id,))
        return self._row(rows[0]) if rows else None

    @staticmethod
    def _row(r: dict) -> dict:
        for k in ("item", "reasons", "verdicts", "solver", "checked_answer", "provenance", "usage"):
            if k in r:
                r[k] = _j(r[k])
        return r

    def unseen(self, student: str, skill: str, band: str | None = None, type_: str | None = None) -> list[dict]:
        sql = ["""SELECT id, skill, band, type, difficulty, item, provenance FROM question_candidates q
                  WHERE q.skill = %s AND q.status IN ('verified', 'reviewed')
                    AND NOT EXISTS (SELECT 1 FROM question_seen s WHERE s.student_id = %s AND s.item_id = q.id)"""]
        params: list[Any] = [skill, student]
        if band:
            sql.append("AND q.band = %s")
            params.append(band)
        if type_:
            sql.append("AND q.type = %s")
            params.append(type_)
        sql.append("ORDER BY q.id")
        return [self._row(r) for r in self.db.run(" ".join(sql), params)]

    def counts(self) -> dict[str, int]:
        return {r["status"]: r["n"] for r in self.db.run(
            "SELECT status, count(*) AS n FROM question_candidates GROUP BY status")}

    def texts(self, skill: str) -> list[str]:
        from app.qgen.checks import item_text

        return [item_text(_j(r["item"])) for r in self.db.run(
            "SELECT item FROM question_candidates WHERE skill = %s AND status IN ('verified', 'reviewed')", (skill,))]

    # ---------------- choosing (code only, no model) ----------------
    def pick(self, student: str, skill: str, target: float = 0.5, band: str | None = None,
             type_: str | None = None) -> dict | None:
        """The unseen item whose difficulty is closest to `target` (0..1). Ties broken by id, so it's repeatable."""
        rows = self.unseen(student, skill, band, type_)
        if not rows:
            return None
        return min(rows, key=lambda r: (abs(float(r["difficulty"]) - target), r["id"]))

    def mark_shown(self, student: str, item_id: str) -> None:
        self.db.run("INSERT INTO question_seen (student_id, item_id, at) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                    (student, item_id, now()))

    def prefetch(self, student: str, skill: str, current: dict, prereqs: list[str] | None = None,
                 step: float = 0.15) -> dict[str, dict | None]:
        """Both next items while the student works on `current`: harder if right, easier (or a prerequisite's) if
        wrong. Both come from the pool, so neither costs a call."""
        d = float(current.get("difficulty", 0.5))
        exclude = {current["id"]}
        right = self._pick_excluding(student, skill, min(d + step, 0.95), exclude, harder=True)
        if right:
            exclude.add(right["id"])
        wrong = self._pick_excluding(student, skill, max(d - step, 0.05), exclude, harder=False)
        if wrong is None:
            for p in prereqs or []:
                wrong = self.pick(student, p, max(d - step, 0.05))
                if wrong:
                    break
        return {"right": right, "wrong": wrong}

    def _pick_excluding(self, student: str, skill: str, target: float, exclude: set[str], harder: bool) -> dict | None:
        rows = [r for r in self.unseen(student, skill) if r["id"] not in exclude]
        cur = target - (0.15 if harder else -0.15)
        side = [r for r in rows if (float(r["difficulty"]) >= cur) == harder] or rows
        return min(side, key=lambda r: (abs(float(r["difficulty"]) - target), r["id"])) if side else None

    def next_item(self, student: str, skill: str, target: float = 0.5, *,
                  pyq: Callable[[str], dict | None] | None = None,
                  prereqs: list[str] | None = None) -> tuple[dict | None, str]:
        """Pool → PYQ tagged to the skill → nearest prerequisite's item. Every fallback is logged."""
        got = self.pick(student, skill, target)
        if got:
            return got, "pool"
        if pyq is not None:
            q = pyq(skill)
            if q:
                self.event("fallback", {"skill": skill, "to": "pyq", "id": q.get("id")})
                return q, "pyq"
        for p in prereqs or []:
            got = self.pick(student, p, target)
            if got:
                self.event("fallback", {"skill": skill, "to": "prereq", "prereq": p, "id": got["id"]})
                return got, "prereq"
        self.event("fallback", {"skill": skill, "to": "none"})
        return None, "none"

    def warm_start(self, student: str, skills: list[str], n: int = 3) -> list[dict]:
        """On login: the first n diagnostic items, chosen and ready (one per skill, round robin, medium first)."""
        out: list[dict] = []
        seen: set[str] = set()
        for _ in range(n):
            for s in skills:
                rows = [x for x in self.unseen(student, s) if x["id"] not in seen]
                if rows and len(out) < n:
                    r = min(rows, key=lambda x: (abs(float(x["difficulty"]) - 0.5), x["id"]))
                    out.append(r)
                    seen.add(r["id"])
        return out

    # ---------------- learning from answers ----------------
    def record_answer(self, student: str, item_id: str, correct: bool, ability: float = 0.5) -> float:
        """Elo update of the item's difficulty from one answer. `ability` is the engine's estimate (0..1) for that
        student and skill before the answer. Returns the new difficulty."""
        row = self.get(item_id)
        if row is None:
            raise KeyError(item_id)
        b, th = logit(float(row["difficulty"])), logit(ability)
        p = sigmoid(th - b)
        b_new = b - ELO_K * ((1.0 if correct else 0.0) - p)
        d = sigmoid(b_new)
        self.db.run("UPDATE question_candidates SET difficulty = %s, answers = answers + 1 WHERE id = %s", (d, item_id))
        self.db.run("""INSERT INTO question_seen (student_id, item_id, correct, at) VALUES (%s, %s, %s, %s)
                       ON CONFLICT (student_id, item_id) DO UPDATE SET correct = excluded.correct""",
                    (student, item_id, int(correct), now()))
        return d

    def report(self, item_id: str, note: str = "") -> str:
        """'Report a problem': pulled from the pool after `reports_to_retire` reports; feeds the audit set."""
        self.db.run("UPDATE question_candidates SET reports = reports + 1 WHERE id = %s", (item_id,))
        self.event("report", {"id": item_id, "note": note[:300]})
        row = self.get(item_id)
        if row and row["reports"] >= self.cfg.reports_to_retire and row["status"] in LIVE:
            self.db.run("UPDATE question_candidates SET status = 'retired' WHERE id = %s", (item_id,))
            self.event("retired", {"id": item_id, "reports": row["reports"]})
            return "retired"
        return row["status"] if row else "missing"

    def set_status(self, item_id: str, status: str, who: str = "") -> None:
        """A person reviews or retires an item (pipeline items stop at verified)."""
        self.db.run("UPDATE question_candidates SET status = %s WHERE id = %s", (status, item_id))
        self.event("status", {"id": item_id, "status": status, "by": who})

    def audit_sample(self, n: int = 30, seed: int = 0) -> list[dict]:
        """The weekly audit: n accepted items, a seeded sample."""
        import random

        rows = [self._row(r) for r in self.db.run(
            "SELECT id, skill, band, type, item, provenance FROM question_candidates WHERE status = 'verified' "
            "ORDER BY id")]
        random.Random(seed).shuffle(rows)
        return rows[:n]


class Refiller:
    """Low-watermark refill in the background. `produce(skill, band)` runs the full pipeline and returns candidates;
    at most one refill per skill × band runs at a time, and the student keeps drawing from what's left."""

    def __init__(self, pool: Pool, produce: Callable[[str, str], list], workers: int = 2) -> None:
        self.pool, self.produce = pool, produce
        self.ex = ThreadPoolExecutor(max_workers=workers)
        self.running: dict[tuple[str, str], Future] = {}
        self._lock = threading.Lock()

    def maybe_refill(self, student: str, skill: str, band: str) -> Future | None:
        if len(self.pool.unseen(student, skill, band)) >= self.pool.cfg.low_watermark:
            return None
        key = (skill, band)
        with self._lock:
            f = self.running.get(key)
            if f and not f.done():
                return f
            self.pool.event("refill", {"skill": skill, "band": band})
            f = self.ex.submit(self._run, skill, band)
            self.running[key] = f
            return f

    def _run(self, skill: str, band: str) -> int:
        added = 0
        for c in self.produce(skill, band):
            if self.pool.add(c) and getattr(c, "status", "") == "verified":
                added += 1
        return added
