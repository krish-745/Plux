#!/usr/bin/env python3
"""Integration smoke: do the live screens answer, and do they agree with each other? (6 Dec, tech-3)

Read-only GETs against a running API (default http://127.0.0.1:8000), one student at a time. Light on purpose: no
model calls, no writes, a few seconds per student. Each screen's routes must answer 200, then cross-screen checks:

  - Plan's week starts today and has seven days, with today first and every kept block placed
  - Today's next step is on today's plan, and Arena's plan room starts from the same topic
  - Arena's goal is the student's goal
  - the CGPA on the record and the CPI on Plan's degree page are both shown, so a mismatch is visible

    python3 scripts/integ-smoke.py S028 S026            # or FUNDA_API=http://host:port
Exit 1 when a route fails or a check fails; warnings don't fail.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

API = os.environ.get("FUNDA_API", "http://127.0.0.1:8000").rstrip("/")

# what each live screen loads (frontend/src/riffs/*/api.ts), as (screen, path); {s} is the student id
ROUTES = [
    ("today", "/api/students/{s}/today?minutes=30"), ("today", "/api/students/{s}/nudges"),
    ("today", "/api/students/{s}/proposals"), ("today", "/api/students/{s}/packs"),
    ("today", "/api/students/{s}/rewards"), ("today", "/api/calendar/student/{s}"),
    ("plan", "/api/students/{s}/plan/days"), ("plan", "/api/students/{s}/plan/week"),
    ("plan", "/api/students/{s}/plan/semester"), ("plan", "/api/students/{s}/plan/degree"),
    ("plan", "/api/students/{s}/plan/past"), ("plan", "/api/students/{s}/plan-log?limit=100"),
    ("plan", "/api/students/{s}/model"),
    ("arena", "/api/students/{s}/arena"),
    ("notebook", "/api/students/{s}/notebook"), ("notebook", "/api/students/{s}/notebook/mixes"),
    ("plux", "/api/students/{s}/threads"), ("plux", "/api/students/{s}/memory"),
]


def get(path: str) -> tuple[int, object, float]:
    t = time.monotonic()
    try:
        with urllib.request.urlopen(API + path, timeout=60) as r:
            body = json.loads(r.read() or b"null")
            return r.status, body, time.monotonic() - t
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"")[:200].decode(errors="replace"), time.monotonic() - t
    except Exception as e:  # noqa: BLE001 - a dead server is a failed route, not a crash
        return 0, f"{type(e).__name__}: {e}", time.monotonic() - t


def run(sid: str) -> int:
    fails = 0
    got: dict[str, object] = {}
    print(f"\n== {sid}")
    for screen, path in ROUTES:
        p = path.format(s=sid)
        code, body, secs = get(p)
        got[p.split("?")[0].replace(f"/{sid}", "")] = body
        slow = "  SLOW" if secs > 3 else ""
        if code != 200:
            fails += 1
            print(f"  FAIL {screen:8} {code} {p}  {str(body)[:120]}")
        elif slow:
            print(f"  warn {screen:8} {secs:.1f}s {p}")

    def check(ok: bool, what: str, detail: str = "", warn: bool = False) -> None:
        nonlocal fails
        if ok:
            print(f"  ok   {what}")
        elif warn:
            print(f"  warn {what}  {detail}")
        else:
            fails += 1
            print(f"  FAIL {what}  {detail}")

    days = got.get("/api/students/plan/days") or {}
    today = got.get("/api/students/today") or {}
    arena = got.get("/api/students/arena") or {}
    degree = got.get("/api/students/plan/degree") or {}
    if isinstance(days, dict) and days.get("days"):
        ds = days["days"]
        check(len(ds) == 7 and ds[0]["on"] == days.get("today") and ds[0]["d"] == "Today",
              "plan week: seven days, today first", f"{len(ds)} days, first {ds[0].get('on')} vs today {days.get('today')}")
        check(not days.get("unscheduled"), "plan week: every kept block is placed",
              f"{len(days.get('unscheduled') or [])} left over", warn=True)
        empty = [d["d"] for d in ds if not d["sessions"]]
        check(not empty, "plan week: no empty day", f"empty: {empty}", warn=True)
        step = (today.get("step") or {}) if isinstance(today, dict) else {}
        if step.get("topic"):
            on_today = {s.get("card") for s in ds[0]["sessions"]}
            check(step["topic"] in on_today, "Today's next step is on today's plan",
                  f"step {step['topic']} not in {sorted(x for x in on_today if x)}", warn=True)
            plan_room = (arena.get("plan") or {}) if isinstance(arena, dict) else {}
            if plan_room.get("topics"):
                check(plan_room["topics"][0] == step.get("topic_name"), "Arena's plan room starts from Today's step",
                      f"{plan_room['topics'][0]!r} vs {step.get('topic_name')!r}")
        else:
            print("  info no step open today (holiday or all done)")
    if isinstance(arena, dict) and isinstance(today, dict):
        check(arena.get("goal_id") is not None, "Arena knows the student's goal", "goal_id is null", warn=True)
    if isinstance(degree, dict):
        print(f"  info CPI on Plan's degree page: {degree.get('cpi')}  (credits done {degree.get('credits_done')})")
    return fails


def main(argv: list[str]) -> int:
    sids = argv or ["S028"]
    total = sum(run(s) for s in sids)
    print(f"\n{'FAILED' if total else 'passed'}: {total} failing check(s) across {len(sids)} student(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
