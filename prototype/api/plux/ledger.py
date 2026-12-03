"""Where a turn's writes go. A turn stages its writes; the ledger commits them only when the turn ends without a
fallback (R08: a propose_change before an outage writes nothing).

StoreLedger (DEFAULT, T228) is the app's: memory goes through the base's store (memory_store: the gate, T200's health
refusals, supersede, the cap) and Forget through the base's cascade (forget.forget, T154), so the Professor and Plux
share one memory and one Forget. Its `rows` keep what was written, never what a memory says (no name, description or
body), so a Forget leaves nothing behind here.

MemoryLedger keeps memories in process: the test double the agent's unit tests and the offline Plux eval pass in. Same
interface: memories, index, recall, gate, commit, rows, clear."""
from __future__ import annotations

import threading
from typing import Any

from prototype.api import memory

PUBLIC = ("id", "type", "name", "description", "body", "status", "origin", "pinned", "learned_day", "expires_day",
          "use_count")  # JSON-safe fields of a memory row: tool results are json.dumps'd


def _public(row: dict) -> dict:
    return {k: row.get(k) for k in PUBLIC}


def _short(rows: list[dict]) -> list[dict[str, Any]]:
    return [{"id": m["id"], "type": m["type"], "name": m["name"], "body": m["body"]} for m in rows]


def recall(memories: list[dict[str, Any]], query: str = "", ids: list[int] | None = None) -> list[dict[str, Any]]:
    """By id, else by shared words (the base's word rule), over the live rows MemoryLedger holds."""
    if ids:
        hits = [m for m in memories if m["id"] in set(ids)]
    else:
        q = memory.words(query)
        hits = [m for m in memories if q & memory.words(f"{m['name']} {m['description']} {m['body']}")]
    return _short(hits)


def _fill(w: dict, **result: Any) -> None:
    """Tell the tool's result what the commit did (the id exists only once the row is written)."""
    res = w.get("result")
    if isinstance(res, dict):
        if "error" in result:
            res.clear()
        res.update(result)


class StoreLedger:
    """The base's memory store and Forget, behind the turn's staging."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self.rows.clear()

    def memories(self, student_id: str) -> list[dict]:
        from prototype.api import memory_store

        return [] if memory_store.paused(student_id) else [_public(r) for r in memory_store.rows(student_id)]

    def index(self, student_id: str, mems: list[dict]) -> list[str]:
        from prototype.api import memory_store

        return memory_store.index_lines(student_id)

    def gate(self, student_id: str, cand: dict) -> tuple[dict | None, str | None]:
        from prototype.api import memory_store

        return memory_store.gate(student_id, cand)

    def recall(self, student_id: str, query: str, ids: list[int] | None, qvec: list[float] | None = None) -> list[dict]:
        """By id over the live rows; else the base's body search (full text fused with vectors when on)."""
        from prototype.api import memory_store

        if ids:
            live = {m["id"]: m for m in self.memories(student_id)}
            return _short([live[i] for i in ids if i in live])
        if not query.strip():
            return []
        found, _mode = memory_store.bodies(student_id, query, qvec=qvec)
        return _short(found)

    def commit(self, writes: list[dict]) -> list[dict]:
        from prototype.api import forget, memory_store

        out = []
        for w in writes:
            w = dict(w)
            if w["kind"] == "memory":
                sid = w["student_id"]
                if w["status"] == "forgotten":
                    done = forget.forget(sid, w["id"])
                    row = {"kind": "memory", "status": "forgotten" if done else "missing", "student_id": sid,
                           "id": w["id"]}
                    if not done:
                        _fill(w, **_error("not_found", what="memory", id=w["id"]))
                else:
                    cand = {k: w.get(k) or "" for k in ("type", "name", "description", "body")}
                    saved, why = memory_store.save(sid, cand, origin="stated", actor="student",
                                                   untrusted=w["status"] == "proposed")
                    if saved is None:
                        _fill(w, **_error("refused", reason=why))
                        row = {"kind": "memory", "status": "refused", "student_id": sid}
                    else:
                        _fill(w, id=saved["id"], status=saved["status"])
                        row = {"kind": "memory", "status": saved["status"], "student_id": sid, "id": saved["id"],
                               "action": saved["action"]}
            else:
                w.pop("result", None)
                row = w
            with self._lock:
                self.rows.append(row)
            out.append(dict(row))
        return out


def _error(code: str, **detail: Any) -> dict:
    return {"error": code, "detail": detail}


class MemoryLedger:
    """In process: the test double for the agent's unit tests and the offline Plux eval."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._mem: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def clear(self) -> None:
        with self._lock:
            self.rows.clear()
            self._mem.clear()

    def memories(self, student_id: str) -> list[dict]:
        with self._lock:
            return [dict(m) for m in self._mem.get(student_id, []) if m["status"] == "active"]

    def index(self, student_id: str, mems: list[dict]) -> list[str]:
        return memory.index(mems)

    def gate(self, student_id: str, cand: dict) -> tuple[dict | None, str | None]:
        return memory.check(cand.get("type", ""), cand.get("name", ""), cand.get("description", ""),
                            cand.get("body") or "")

    def recall(self, student_id: str, query: str, ids: list[int] | None, qvec: list[float] | None = None) -> list[dict]:
        return recall(self.memories(student_id), query, ids)

    def commit(self, writes: list[dict]) -> list[dict]:
        with self._lock:
            out = []
            for w in writes:
                w = dict(w)
                res = w.pop("result", None)
                if w["kind"] == "memory":
                    mems = self._mem.setdefault(w["student_id"], [])
                    if w["status"] == "forgotten":
                        target = next((m for m in mems if m["id"] == w["id"] and m.get("name")), None)
                        if target is not None:
                            name = target["name"]
                            for m in (entry for entry in mems if entry.get("name") == name):
                                m["status"] = "forgotten"
                                for field in ("name", "description", "body"):
                                    del m[field]
                    else:
                        old = [m for m in mems if m.get("name") == w["name"] and m["status"] == "active"]
                        for m in old:  # same name supersedes (llm_v2_b §8)
                            m["status"] = "superseded"
                        w["id"] = 1 + max((m["id"] for m in mems), default=0)
                        mems.append(w)
                        if isinstance(res, dict):
                            res["id"] = w["id"]
                self.rows.append(w)
                out.append(dict(w))
            return out


DEFAULT = StoreLedger()
