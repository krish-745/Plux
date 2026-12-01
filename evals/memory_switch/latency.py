"""Latency for meaning match (memory-architecture-v2 §9: extra p95 turn time under 150 ms, cache cold). PLAN B-2d.2b.

Two parts, measured separately because they cost different things:
  embed   one message, embedded through the model door, cold (every message different): what a turn waits on at most.
          The turn starts it in parallel with route(); kb note search reuses the same vector (retrieval_port.kb_qv),
          so on turns that read notes it replaces kb's own embedding instead of adding one.
  rank    memory_store.bodies with a vector against without one (12 memories): the extra database work.

    DATABASE_URL=... [LLM_FAKE=1] python -m evals.memory_switch.latency [--n 30]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

from evals.memory_switch.cases import PERSONAS, PROBES

OUT = Path(__file__).resolve().parents[2] / "evals" / "out" / "memory_latency.json"
SID = "LAT01"


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))], 1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args(argv)
    import os

    os.environ["MEMORY_RETRIEVAL"] = "hybrid"
    from prototype.api import main as _app  # noqa: F401  (registers every job handler, embed_rows included)
    from prototype.api import db, jobs, memory_store, vectors
    from prototype.api.llm import get_llm

    db.migrate()  # the memory and vector tables, if this database lacks them
    llm = get_llm()
    if llm is None or not vectors.enabled():
        print("vectors are off: set EMBEDDING_MODEL and a model (or LLM_FAKE=1)")
        return 1
    msgs = [m for _, _, m, _ in PROBES]
    embed_ms = []
    for i in range(a.n):
        text = f"{msgs[i % len(msgs)]} ({i})"  # a new text each time: no cache, no provider-side reuse
        t0 = time.perf_counter()
        r = llm.door.embed([text], "embed_query", SID, 10.0)
        embed_ms.append((time.perf_counter() - t0) * 1000)
        if r is None:
            print("embedding failed")
            return 1
    with db.cursor() as cur:
        for t in ("p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_vectors"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (SID,))
    for _id, typ, name, desc, body in PERSONAS["P1"]:
        memory_store.save(SID, {"type": typ, "name": name, "description": desc, "body": body})
    jobs.run_pending()
    q = llm.door.embed([msgs[0]], "embed_query", SID, 10.0).vectors[0]
    with_v, without = [], []
    for i in range(a.n):
        m = msgs[i % len(msgs)]
        t0 = time.perf_counter()
        memory_store.bodies(SID, m, None, None)
        without.append((time.perf_counter() - t0) * 1000)
        t0 = time.perf_counter()
        memory_store.bodies(SID, m, None, q)
        with_v.append((time.perf_counter() - t0) * 1000)
    with db.cursor() as cur:
        for t in ("p1_memory", "p1_memory_log", "p1_memory_tombstones", "p1_vectors"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (SID,))
    out = {
        "model": vectors.model_key(), "n": a.n,
        "embed_ms": {"p50": pct(embed_ms, 0.5), "p95": pct(embed_ms, 0.95), "max": round(max(embed_ms), 1)},
        "rank_ms_words": {"p50": pct(without, 0.5), "p95": pct(without, 0.95)},
        "rank_ms_hybrid": {"p50": pct(with_v, 0.5), "p95": pct(with_v, 0.95)},
        "rank_extra_p95_ms": round(pct(with_v, 0.95) - pct(without, 0.95), 1),
        "embed_mean_ms": round(statistics.mean(embed_ms), 1),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
