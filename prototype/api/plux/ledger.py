"""Where a turn's writes go. A turn stages its writes; the ledger commits them only when the turn ends without a
fallback (R08: a propose_change before an outage writes nothing).

MemoryLedger keeps them in process (evals, tests, and the app until B-2a.7 moves the turn's writes into one database
transaction). The memory rules and index are the base's (prototype/api/memory.py); only the search over this in-process
list lives here, since the base's search runs on the database (memory_store)."""
from __future__ import annotations

import threading
from typing import Any

from prototype.api import memory


def recall(memories: list[dict[str, Any]], query: str = "", ids: list[int] | None = None) -> list[dict[str, Any]]:
    """By id, else by shared words (the base's word rule), over the live rows MemoryLedger holds."""
    if ids:
        hits = [m for m in memories if m["id"] in set(ids)]
    else:
        q = memory.words(query)
        hits = [m for m in memories if q & memory.words(f"{m['name']} {m['description']} {m['body']}")]
    return [{"id": m["id"], "type": m["type"], "name": m["name"], "body": m["body"]} for m in hits]


class MemoryLedger:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._mem: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def memories(self, student_id: str) -> list[dict]:
        return [m for m in self._mem.get(student_id, []) if m["status"] == "active"]

    def commit(self, writes: list[dict], turn: dict | None = None) -> list[dict]:
        with self._lock:
            if turn:
                self.turns = getattr(self, "turns", []) + [turn]
            out = []
            for w in writes:
                w = dict(w)
                if w["kind"] == "memory":
                    mems = self._mem.setdefault(w["student_id"], [])
                    if w["status"] == "forgotten":
                        for m in mems:
                            if m["id"] == w["id"]:
                                m["status"] = "forgotten"
                    else:
                        old = [m for m in mems if m["name"] == w["name"] and m["status"] == "active"]
                        for m in old:  # same name supersedes (llm_v2_b §8)
                            m["status"] = "superseded"
                        w["id"] = 1 + max((m["id"] for m in mems), default=0)
                        mems.append(w)
                self.rows.append(w)
                out.append(w)
            return out


DEFAULT = MemoryLedger()


def card_reason(kind: str, payload: dict, why: str | None) -> str:
    """The card's words come from code (E1: code owns every number); the model's `why` only for a kind code can't say."""
    p = payload or {}
    said = {"set_hours": lambda: f"your weekly hours are now {p.get('hours_per_week'):g}",
            "reject_course": lambda: f"{p.get('code')} comes out of your plan",
            "change_goal": lambda: f"your goal becomes {p.get('goal_id')}",
            "choose_option": lambda: f"you take option {p.get('choice')}"}.get(kind)
    try:
        return said() if said else (why or kind.replace("_", " "))
    except (TypeError, ValueError):
        return why or kind.replace("_", " ")


class DbLedger:
    """The app's ledger (B-2a.7): a turn's staged writes go to the base's stores in one database transaction, so a
    failure part-way leaves none of them. The base's modules share one thread-local connection (db.cursor), so their
    own transactions nest inside this one as savepoints.

    change -> proposals.create (the card the student decides on); memory -> memory_store.save (the gate runs again)
    or forget.forget. profile, check and session writes come with B-2a.5."""

    def __init__(self, stores: Any) -> None:
        self.stores = stores

    def memories(self, student_id: str) -> list[dict]:
        return self.stores.memories(student_id) or []

    def commit(self, writes: list[dict], turn: dict | None = None) -> list[dict]:
        """The turn's two rows (the student's words and the reply), then every staged write, in one transaction.
        Anything that raises rolls all of it back: no turn row, card, memory or job is left."""
        if not writes and not turn:
            return []
        from prototype.api import db
        out: list[dict] = []
        with db.cursor() as cur, cur.connection.transaction():
            if turn:
                self._turn_rows(cur, turn)
            for w in writes:
                out.append({**w, "result": self._one(w)})
        return out

    @staticmethod
    def _turn_rows(cur, t: dict) -> None:
        from psycopg.types.json import Jsonb
        session = t.get("session_id") or "plux"
        cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, intent, kind) "
                    "VALUES (%s,%s,'student',%s,%s,'main')", (t["student_id"], session, t["text"], t["intent"]))
        cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, intent, source, reply, latency_ms, kind) "
                    "VALUES (%s,%s,'professor',%s,%s,%s,%s,%s,'main')",
                    (t["student_id"], session, t["reply"], t["intent"], t["source"], Jsonb(t.get("detail") or {}),
                     t.get("ms")))

    def _one(self, w: dict) -> dict:
        from prototype.api import forget, memory_store, proposals
        sid = w["student_id"]
        if w["kind"] == "change":
            return proposals.create(self.stores.w, sid, w["change"], w["payload"], origin="student_request",
                                    reason=card_reason(w["change"], w["payload"], w.get("why")),
                                    request_text=w.get("request_text") or "")
        if w["kind"] == "memory" and w["status"] == "forgotten":
            return {"forgotten": forget.forget(sid, int(w["id"]))}
        if w["kind"] == "memory":
            cand = {k: w.get(k) for k in ("type", "name", "description", "body")}
            row, why = memory_store.save(sid, cand, origin="stated", untrusted=w["status"] == "proposed")
            return {"saved": bool(row), "why": why, "id": (row or {}).get("id")}
        return {"status": "not_built", "kind": w["kind"]}
