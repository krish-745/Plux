"""Measure full fake-model turn time on both cut-over routes in an isolated test database."""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
from time import perf_counter
from uuid import uuid4

from evals.privacy.run import say, say_plux


def measure(client, sid: str, turns: int, warmup: int = 1) -> dict:
    if turns < 1 or warmup < 0:
        raise ValueError("Use at least one measured turn and a nonnegative warmup")

    samples = {"professor": [], "plux": []}
    run_id = uuid4().hex[:8]
    for i in range(warmup + turns):
        # Alternate order and use fresh text to keep route order and cache hits from skewing the comparison.
        routes = (("professor", say), ("plux", say_plux))
        if i % 2:
            routes = routes[::-1]
        for route, send in routes:
            started = perf_counter()
            reply = send(client, sid, f"What should I focus on in my study plan? Checkpoint {run_id}-{i}.")
            elapsed = (perf_counter() - started) * 1000
            if reply["status"] != 200 or not reply.get("text") or reply.get("fallback"):
                raise RuntimeError(f"{route} turn {i} failed")
            if i >= warmup:
                samples[route].append(elapsed)

    result = {}
    for route, times in samples.items():
        ordered = sorted(times)
        result[route] = {
            "turns": len(times),
            "p50_ms": round(statistics.median(times), 2),
            "p95_ms": round(ordered[math.ceil(0.95 * len(times)) - 1], 2),
        }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turns", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--db", default=os.getenv("P1_TEST_DB", "funda_t_cutover_latency"))
    args = parser.parse_args(argv)
    if args.turns < 1 or args.warmup < 0:
        parser.error("Use at least one measured turn and a nonnegative warmup")
    if not args.db.startswith("funda_t_"):
        parser.error("Use an isolated funda_t_ database")

    from evals.conversation_db import setup

    os.environ["PLUX_AGENT_TOOLS"] = "1"
    os.environ["PLUX_LANES_L"] = "0"
    with setup(fake=True, database=args.db) as client:
        from prototype.api.engine import world

        result = measure(client, world().student_ids[0], args.turns, args.warmup)
    print(json.dumps({"mode": "fake", "scope": "full response, no provider calls",
                      "warmup_turns_per_route": args.warmup, "routes": result}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
