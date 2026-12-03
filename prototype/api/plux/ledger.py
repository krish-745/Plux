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

    def clear(self) -> None:
        with self._lock:
            self.rows.clear()
            self._mem.clear()

    def memories(self, student_id: str) -> list[dict]:
        with self._lock:
            return [dict(m) for m in self._mem.get(student_id, []) if m["status"] == "active"]

    def commit(self, writes: list[dict]) -> list[dict]:
        with self._lock:
            out = []
            for w in writes:
                w = dict(w)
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
                self.rows.append(w)
                out.append(dict(w))
            return out


DEFAULT = MemoryLedger()
