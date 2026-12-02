"""Where a turn's writes go. A turn stages its writes; the ledger commits them only when the turn ends without a
fallback (R08: a propose_change before an outage writes nothing).

MemoryLedger keeps them in process (evals, tests, and the app until Track C lands its p1_memory store)."""
from __future__ import annotations

import threading


class MemoryLedger:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._mem: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def memories(self, student_id: str) -> list[dict]:
        return [m for m in self._mem.get(student_id, []) if m["status"] == "active"]

    def commit(self, writes: list[dict]) -> list[dict]:
        with self._lock:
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
