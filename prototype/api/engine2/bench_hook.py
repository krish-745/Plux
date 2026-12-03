"""Time the v2 shadow hook per live submit (T052).

    BENCH_DATABASE_URL=postgresql://funda:funda@127.0.0.1:5433/<scratch db> \
        python -m prototype.api.engine2.bench_hook [--submits 200]

Runs real block submits through the app on dev students (one block per student, round robin), and times only
`shadow.record_submit_async`, the work the hook adds to the request (the job itself runs on the worker; its time is
printed too, and the bench waits for the queue before it ends). Prints median and p95 in ms; flags p95 above 50 ms.
It refuses the shared dev database: point it at a throwaway one (the same kind prototype/api/tests uses).
"""

from __future__ import annotations

import argparse
import os
import statistics
import sys
import time

BUDGET_P95_MS = 50.0


def _percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submits", type=int, default=200)
    args = parser.parse_args()

    url = os.environ.get("BENCH_DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        print("set BENCH_DATABASE_URL to a throwaway Postgres database", file=sys.stderr)
        return 2
    if url.rsplit("/", 1)[-1].split("?")[0] == "funda":
        print("refusing the shared dev database 'funda'", file=sys.stderr)
        return 2
    os.environ["DATABASE_URL"] = url
    os.environ["LLM_MODEL"] = ""  # templates only, no outbound calls
    os.environ["EMBEDDING_MODEL"] = ""
    import tempfile

    os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix="bench_hook_")

    from fastapi.testclient import TestClient

    from prototype.api import engine
    from prototype.api.engine2 import shadow
    from prototype.api.main import app

    engine._world = None
    hook_ms: list[float] = []  # added to the request: the enqueue call
    job_ms: list[float] = []  # on the worker: one record_submit
    total_ms: list[float] = []
    failures = 0
    original, original_async = shadow.record_submit, shadow.record_submit_async

    def timed_job(*a, **kw):
        nonlocal failures
        start = time.perf_counter()
        try:
            return original(*a, **kw)
        except Exception:
            failures += 1
            raise
        finally:
            job_ms.append((time.perf_counter() - start) * 1000)

    def timed(*a, **kw):
        start = time.perf_counter()
        try:
            return original_async(*a, **kw)
        finally:
            hook_ms.append((time.perf_counter() - start) * 1000)

    shadow.record_submit, shadow.record_submit_async = timed_job, timed
    try:
        with TestClient(app) as client:
            client.post("/api/admin/reset").raise_for_status()
            students = [s["id"] for s in client.get("/api/students").json()]
            done = 0
            guard = 0
            while done < args.submits and guard < args.submits * 3:
                sid = students[guard % len(students)]
                guard += 1
                today = client.get(f"/api/students/{sid}/today").json()
                topic = (today.get("step") or {}).get("topic")
                if not topic:
                    continue
                questions = client.get(f"/api/students/{sid}/blocks/{topic}").json().get("questions", [])
                answers = [{"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0, "seconds": 30}
                           for q in questions if q["gradable"]]
                if not answers:
                    continue
                start = time.perf_counter()
                r = client.post(f"/api/students/{sid}/blocks/{topic}/answers", json={"answers": answers})
                total_ms.append((time.perf_counter() - start) * 1000)
                r.raise_for_status()
                done += 1
        shadow.flush()
    finally:
        shadow.record_submit, shadow.record_submit_async = original, original_async

    if not hook_ms:
        print("no submit reached the hook", file=sys.stderr)
        return 1
    median, p95 = statistics.median(hook_ms), _percentile(hook_ms, 0.95)
    print(f"submits {len(hook_ms)}  jobs run {len(job_ms)}  hook failures {failures}")
    if job_ms:
        print(f"worker job:      median {statistics.median(job_ms):.1f} ms  p95 {_percentile(job_ms, 0.95):.1f} ms")
    print(f"added to request: median {median:.1f} ms  p95 {p95:.1f} ms  max {max(hook_ms):.1f} ms")
    print(f"whole submit:    median {statistics.median(total_ms):.1f} ms  p95 {_percentile(total_ms, 0.95):.1f} ms")
    if p95 > BUDGET_P95_MS:
        print(f"FLAG: p95 {p95:.1f} ms is over the {BUDGET_P95_MS:.0f} ms budget")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
