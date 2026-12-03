"""Plan-change latency, micro and macro, by trigger (T020 follow-up to R1's first-plan timing).

Runs the closed loop for chosen students under a preset, times every public re-plan call on the Buddy, and the
parts inside it (semester solve, week build, remediation path, verifier, narration, saving). The student, the
answers and the commands are the same as prototype_1.full_run. No LLM: narration is the template.

  micro = a re-plan after answers (process_events): the week, holds, offers and remediation change; the semester is kept
  macro = a re-plan that re-solves the semester (INIT, reject course T5, change goal T6, option B)

.venv/bin/python -m experiments.t020.timing --students S028,S026,S013 --weeks 14 --preset i502
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from experiments.prototype_1_3 import macro, micro, orchestrator as O, realdata as R, settings
from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.real_run import make_world, run_student
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import Calibration

OUT = Path(__file__).resolve().parent / "out"
ROWS: list[dict] = []
PARTS: list[dict[str, float]] = []  # parts of the call in progress


def _timed_part(fn, name):
    def w(*a, **k):
        t = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            if PARTS:
                PARTS[-1][name] += (time.perf_counter() - t) * 1000
    return w


def _timed_call(fn, kind):
    def w(self, *a, **k):
        PARTS.append(defaultdict(float))
        t = time.perf_counter()
        out = fn(self, *a, **k)
        ms = (time.perf_counter() - t) * 1000
        parts = PARTS.pop()
        trig = (out.get("triggers") or ["?"])
        ROWS.append(dict(kind=kind, method=fn.__name__, trigger=trig[0], triggers=trig, changed=out["changed"], ms=ms, parts=dict(parts)))
        return out
    return w


def install() -> None:
    O.Buddy.initial_plan = _timed_call(O.Buddy.initial_plan, "macro")
    O.Buddy.process_events = _timed_call(O.Buddy.process_events, "micro")
    O.Buddy.process_event = _timed_call(O.Buddy.process_event, "micro")
    O.Buddy.reject_course = _timed_call(O.Buddy.reject_course, "macro")
    O.Buddy.change_goal = _timed_call(O.Buddy.change_goal, "macro")
    macro.solve_macro = _timed_part(macro.solve_macro, "semester_solve")
    micro.build_week = _timed_part(micro.build_week, "week_build")
    micro.remediation_path = _timed_part(micro.remediation_path, "remediation")
    O.verify_plan = _timed_part(O.verify_plan, "verifier")
    O.narrate = _timed_part(O.narrate, "narration")
    Store.append_event = _timed_part(Store.append_event, "evidence_update")
    Store.save_plan = _timed_part(Store.save_plan, "save")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))]


def summarise(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["kind"], r["trigger"])].append(r)
    out = []
    for (kind, trig), rs in sorted(groups.items()):
        ms = [r["ms"] for r in rs]
        parts = defaultdict(list)
        for r in rs:
            for k, v in r["parts"].items():
                parts[k].append(v)
        out.append(dict(kind=kind, trigger=trig, n=len(rs), changed=sum(r["changed"] for r in rs),
                        p50=statistics.median(ms), p95=pct(ms, 0.95), max=max(ms), mean=statistics.fmean(ms),
                        parts={k: statistics.fmean(v) for k, v in parts.items()}))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", default="S028,S026,S013")
    ap.add_argument("--weeks", type=int, default=14)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--skip-p", type=float, default=0.1)
    ap.add_argument("--forget-h", type=float, default=30.0)
    ap.add_argument("--preset", default="i502")
    ap.add_argument("--engine", default="V7_floor_decay")
    a = ap.parse_args(argv)
    settings.use(a.preset)
    install()
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    t0 = time.time()
    with V.installed(V.VARIANTS[a.engine]):
        for sid in a.students.split(","):
            p, h = R.read_student(sid)
            prof = R.profile_dict(p, kg, c2l)
            truth = R.leaf_truth(h, c2l, leaves, a.seed)
            st = Store(kg, Calibration(), path=":memory:")
            buddy = O.Buddy(st, rules=dict(REAL_RULES))
            st.reset_all([prof])
            run_student(buddy, sid, truth, a.weeks, a.seed, a.skip_p, a.forget_h)
            plan = st.latest_plan(sid)[1]
            planned = [c for cs in plan["semesters"].values() for c in cs]
            pick = next((c for c in planned if (kg.courses[c].elective_slot or "").startswith("DE-")), None)
            if pick:
                buddy.reject_course(sid, pick)
            buddy.change_goal(sid, "GOAL_AI" if plan["goal_id"] != "GOAL_AI" else "GOAL_SDE")
    summ = summarise(ROWS)
    OUT.mkdir(exist_ok=True)
    (OUT / "timing_rows.json").write_text(json.dumps(ROWS))
    (OUT / "timing_summary.json").write_text(json.dumps(summ, indent=1))
    print(f"{len(ROWS)} re-plans, {a.students}, {a.weeks} weeks, preset {a.preset}, {time.time() - t0:.0f}s total\n")
    print(f"{'kind':6} {'trigger':11} {'n':>5} {'chg':>5} {'p50 ms':>8} {'p95':>8} {'max':>8}  parts (mean ms)")
    for s in summ:
        parts = ", ".join(f"{k} {v:.1f}" for k, v in sorted(s["parts"].items(), key=lambda kv: -kv[1]))
        print(f"{s['kind']:6} {s['trigger']:11} {s['n']:5} {s['changed']:5} {s['p50']:8.1f} {s['p95']:8.1f} {s['max']:8.1f}  {parts}")
    for kind in ("micro", "macro"):
        ms = [r["ms"] for r in ROWS if r["kind"] == kind]
        if ms:
            print(f"ALL {kind}: n={len(ms)} p50 {statistics.median(ms):.1f} p95 {pct(ms, .95):.1f} max {max(ms):.1f} ms")


if __name__ == "__main__":
    main()
