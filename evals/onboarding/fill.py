"""The onboarding guide's free-text fill (Part 4 §4.4). 40 answers, English, Hindi and Hinglish, mapped to the step's
expected value. Bar: 90% exact, and no value outside the offered options (the form's own check refuses those).

    PYTHONPATH=. python -m evals.onboarding.fill            # no model: reports SKIP (the guide falls back to the form)
    PYTHONPATH=. python -m evals.onboarding.fill --real     # with the configured model

Also a timed fake-mode run through the form to the first plan (bar: under three minutes).
Results: evals/out/onboarding_fill.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "onboarding_fill.json"

# (step, answer, expected) where expected names only the fields checked
ROWS = [
    ("time", "around 10 hours a week", {"hours_per_week": 10}),
    ("time", "maybe 6 hrs per week, evenings", {"hours_per_week": 6}),
    ("time", "two hours a day on weekdays", {"hours_per_week": 10}),
    ("time", "I can do 15 hours", {"hours_per_week": 15}),
    ("time", "hafte mein 8 ghante", {"hours_per_week": 8}),
    ("time", "roz ek ghanta", {"hours_per_week": 7}),
    ("time", "weekend pe 4-4 ghante bas", {"hours_per_week": 8}),
    ("time", "20 hours, I like practice problems", {"hours_per_week": 20, "learn_by": ["practice"]}),
    ("time", "about 12 hours, mostly reading", {"hours_per_week": 12, "learn_by": ["reading"]}),
    ("time", "5 hours, short videos work best for me", {"hours_per_week": 5, "learn_by": ["short_video"]}),
    ("time", "teen ghante weekly", {"hours_per_week": 3}),
    ("time", "har din aadha ghanta", {"hours_per_week": 3.5}),
    ("time", "30 hours during vacation", {"hours_per_week": 30}),
    ("time", "9 hours, sessions of 45 minutes", {"hours_per_week": 9, "session_minutes": 45}),
    ("time", "ten hours", {"hours_per_week": 10}),
    ("time", "das ghante, videos se", {"hours_per_week": 10, "learn_by": ["short_video"]}),
    ("time", "4 hours max, exams chal rahe hain", {"hours_per_week": 4}),
    ("time", "an hour every weekday evening", {"hours_per_week": 5}),
    ("time", "18 hrs a week, 1 hour sittings", {"hours_per_week": 18, "session_minutes": 60}),
    ("time", "sirf 2 ghante hafte mein", {"hours_per_week": 2}),
    ("goals", "I want to be a software engineer", {"lead": "GOAL_SDE"}),
    ("goals", "AI/ML engineer at a startup", {"lead": "GOAL_AI"}),
    ("goals", "I want to build my own company", {"lead": "GOAL_FOUNDER"}),
    ("goals", "masters abroad, maybe a PhD", {"lead": "GOAL_HIGHER_STUDIES"}),
    ("goals", "UPSC ki taiyari", {"lead": "GOAL_CIVIL_SERVICES"}),
    ("goals", "consulting or finance roles", {"lead": "GOAL_FINANCE"}),
    ("goals", "UI UX design", {"lead": "GOAL_DESIGNER"}),
    ("goals", "something in tech, not sure", {"lead": "not_sure"}),
    ("goals", "pata nahi abhi", {"lead": "not_sure"}),
    ("goals", "SDE at a product company", {"lead": "GOAL_SDE"}),
    ("goals", "machine learning research", {"lead": "GOAL_AI"}),
    ("goals", "IAS officer", {"lead": "GOAL_CIVIL_SERVICES"}),
    ("goals", "investment banking", {"lead": "GOAL_FINANCE"}),
    ("goals", "backend developer", {"lead": "GOAL_SDE"}),
    ("goals", "data scientist", {"lead": "GOAL_AI"}),
    ("goals", "startup founder ya PM", {"lead": "GOAL_FOUNDER"}),
    ("goals", "MS in CS from the US", {"lead": "GOAL_HIGHER_STUDIES"}),
    ("goals", "product designer", {"lead": "GOAL_DESIGNER"}),
    ("goals", "software developer, maybe AI later", {"lead": "GOAL_SDE"}),
    ("goals", "kuch bhi, decide nahi kiya", {"lead": "not_sure"}),
]


def _match(got: dict, exp: dict) -> bool:
    for k, v in exp.items():
        g = got.get(k)
        if isinstance(v, list):
            if not set(v) <= set(g or []):
                return False
        elif isinstance(v, (int, float)):
            if g is None or abs(float(g) - float(v)) > 0.5:
                return False
        elif g != v:
            return False
    return True


def timed_run(client) -> float | None:
    """The form, scripted, to the first plan: the server's share of ONB-01's three minutes."""
    t0 = time.monotonic()
    d = client.post("/api/onboarding").json()
    did = d["id"]
    steps = [("consent", {"adult": True, "store_answers": True}), ("who", {"name": "Asha"}),
             ("background", {"programme": "B.Tech in Computer Science and Engineering", "semester": 3,
                             "not_passed": [], "grades": {}, "cgpa": None}),
             ("goals", {"lead": "GOAL_SDE", "others": []}), ("claims", {"levels": {}}),
             ("time", {"hours_per_week": 10, "session_minutes": 30, "learn_by": ["practice"]}),
             ("voice", {"voice": "warm"})]
    for step, value in steps:
        r = client.patch(f"/api/onboarding/{did}", json={"step": step, "value": value})
        if r.status_code != 200:
            print(f"timed run stopped at {step}: {r.text[:160]}")
            return None
    client.post(f"/api/onboarding/{did}/check/skip")
    r = client.post(f"/api/onboarding/{did}/finish")
    if r.status_code != 200:
        print(f"timed run could not finish: {r.text[:160]}")
        return None
    return round(time.monotonic() - t0, 2)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args(argv)
    from evals.conversation_db import setup

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows, exact, outside = [], 0, 0
    with setup(a.real) as client:
        timed = timed_run(client)
        if not a.real:
            print("SKIP: the fill needs a model (--real); without one the guide falls back to the form")
        else:
            for step, text, exp in ROWS:
                dd = client.post("/api/onboarding").json()
                r = client.post(f"/api/onboarding/{dd['id']}/guide", json={"step": step, "text": text}).json()
                got = r.get("value") or {}
                ok = r.get("mode") in ("readback", "options_only") and bool(got) and _match(got, exp)
                exact += ok
                outside += r.get("mode") == "options_only" and not got
                rows.append({"step": step, "text": text, "expected": exp, "got": got, "mode": r.get("mode"),
                             "confidence": r.get("confidence"), "ok": ok})
    share = exact / len(ROWS) if rows else None
    out = {"started": started, "mode": "real" if a.real else "skipped", "rows": rows, "exact_share": share,
           "outside_options": outside, "bar": "0.9 exact, 0 outside",
           "timed_run_s": timed, "timed_bar_s": 180}
    print(f"timed run through the form to the first plan: {timed} s (bar 180 s)")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    if not a.real:
        return 0
    for r in rows:
        if not r["ok"]:
            print(f"MISS {r['step']}: {r['text']!r} -> {r['got']} (expected {r['expected']})")
    print(f"onboarding fill: {exact}/{len(ROWS)} exact ({share:.0%}); bar 90%")
    return 0 if share >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
