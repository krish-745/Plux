"""A full run of the pipeline for chosen students, with every plan version saved and explained.

For each student it runs the closed loop (simulated answers from the hidden truth), then two commands (reject a
planned course, change goal) so the semester plan is re-solved too. Writes to --out (default data/real/plans/full_run):

  <id>_plans.sqlite        every plan version (table plan_versions: plan_json and delta_json)
  <id>_semester_plan.md    the semester plan at the start and the end, and every version where it changed
  <id>_weekly_plans.md     the week plan the student faced at the start of each simulated week
  <id>_versions.md         one row per version: trigger, event, what changed
  summary.md               scores, triggers, checks for the whole run

Usage: .venv/bin/python -m experiments.prototype_1_3.full_run --students N01,S004 --weeks 6
Student data is synthetic; the hidden truth is used only by the simulator.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from experiments.kg import kglib
from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.real_run import DAYS_PER_WEEK, make_world, run_student, score
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import Calibration
from experiments.prototype_1_3.verify import verify_plan

OUT = Path(__file__).resolve().parent / "data" / "real" / "plans" / "full_run"
DEFAULT_STUDENTS = "S028,S026,S013,N01,S004"  # three CSE students, two from other branches


def _versions(st: Store, sid: str) -> list[dict]:
    rows = st.db.execute(
        "SELECT version, trigger, trigger_event_id, plan_json, delta_json FROM plan_versions WHERE student_id=? ORDER BY version",
        (sid,),
    ).fetchall()
    days = {}
    for eid, payload in st.db.execute("SELECT event_id, payload_json FROM evidence_log WHERE student_id=?", (sid,)):
        e = json.loads(payload)
        days[eid] = (e["timestamp_days"], e["node_id"], e["signal_type"], e["raw_score"])
    return [
        dict(v=v, trigger=t, event=days.get(eid), plan=json.loads(p), delta=json.loads(d) if d else {})
        for v, t, eid, p, d in rows
    ]


def _course(kg, c: str) -> str:
    k = kg.courses[c]
    slot = f", {k.elective_slot}" if k.elective_slot else ""
    return f"{c} {k.title} ({k.credits}{slot})"


def _sem_table(kg, plan: dict) -> list[str]:
    out = ["| Sem | Courses | Credits |", "| --- | --- | --- |"]
    for s, cs in sorted(plan["semesters"].items(), key=lambda x: int(x[0])):
        cr = sum(kg.courses[c].credits for c in cs)
        out.append(f"| {s} | {'; '.join(_course(kg, c) for c in cs) or '(none)'} | {cr} |")
    return out


def _sem_diff(old: dict, new: dict) -> list[str]:
    where = lambda p: {c: int(s) for s, cs in p["semesters"].items() for c in cs}  # noqa: E731
    a, b = where(old), where(new)
    out = [f"- added {c} in semester {b[c]}" for c in sorted(set(b) - set(a))]
    out += [f"- removed {c} (was semester {a[c]})" for c in sorted(set(a) - set(b))]
    out += [f"- moved {c}: semester {a[c]} -> {b[c]}" for c in sorted(set(a) & set(b)) if a[c] != b[c]]
    return out


def _change(d: dict) -> str:
    bits = []
    for key, label in (("added_courses", "courses +"), ("removed_courses", "courses -"), ("moved_courses", "moved ")):
        if d.get(key):
            bits.append(f"{label}{len(d[key])}")
    for key, label in (
        ("inserted_micro_bundles", "+bundles"),
        ("pruned_micro_bundles", "-bundles"),
        ("updated_micro_bundles", "resized"),
        ("held", "held"),
        ("released", "released"),
    ):
        if d.get(key):
            bits.append(f"{len(d[key])} {label}" if label != "+bundles" and label != "-bundles" else f"{label} {len(d[key])}")
    if d.get("options"):
        bits.append(f"options for {len(d['options'])} topics")
    if d.get("other_changes"):
        bits.append("other: " + ", ".join(d["other_changes"]))
    return "; ".join(bits) or "-"


def _week_lines(plan: dict) -> list[str]:
    out = []
    for b in plan["week"]["blocks"]:
        items = ", ".join(f"{i['activity']} {i['minutes']}m" for i in b["items"])
        out.append(f"- `{b['micro']}` [{b['reason']}] {items}")
        out += [f"    - learn: {r['role']}: [{r['title']}]({r['url']}) ({r['licence']})" for r in b.get("recommended", [])]
    ss = plan["week"].get("self_study", [])
    if ss:
        out += ["", "Self-study (external topics the goal needs; no questions, so not checked):"]
        for s in ss:
            out += [f"- {s['name']} ({s['area']})"] + [f"    - {r['role']}: [{r['title']}]({r['url']})" for r in s["resources"]]
    return out


def report_student(kg, st: Store, sid: str, out: Path, weeks: int, notes: list[str]) -> dict:
    vs = _versions(st, sid)
    prof = st.profile(sid)
    # ---- semester plan
    L = [f"# Semester plan: {sid}", "", f"Goal {vs[0]['plan']['goal_id']}; semester {prof.current_semester} to {prof.last_semester}; "
         f"{len(vs)} versions. One DE per slot is enforced by the solver and the verifier.", "", "## At the start (v1)", ""]
    L += _sem_table(kg, vs[0]["plan"]) + ["", f"## At the end (v{vs[-1]['v']})", ""] + _sem_table(kg, vs[-1]["plan"])
    pg = vs[-1]["plan"].get("programme", {})
    L += ["", "## Programme requirements (last version)", ""]
    if not pg:
        L += ["None: the student is not in the programme the catalogue holds, so no course or slot is compulsory."]
    else:
        L += [f"- compulsory courses still ahead: {len(pg['required'])}", "", "| Slot | Course | Why this one |", "| --- | --- | --- |"]
        L += [f"| {s} | {_course(kg, x['course'])} | {x['pick']} |" for s, x in sorted(pg["slots"].items())]
        L += [""] + [f"- not placed: {k}: {why}" for k, why in sorted(pg["not_placed"].items())]
        L += [f"- missing compulsory courses from earlier semesters: {', '.join(pg['backlog_cores']) or 'none'}"]
        L += [f"- slots missed in past semesters: {', '.join(pg['missed_slots']) or 'none'}"]
        recovery = pg.get("backlog_recovery")
        if recovery:
            L += ["", "## Backlog recovery", ""]
            for code, semester in recovery.get("summer", {}).items():
                L.append(f"- {code} repeats in summer after semester {semester}.")
            for code, semester in recovery["regular"].items():
                if semester is None:
                    L.append(f"- {code} has no placement. {pg['not_placed'][code]}.")
                elif recovery["regular_timing"][code] == "catalogue_pattern":
                    L.append(f"- {code} in semester {semester}, subject to the confirmed timetable.")
                else:
                    L.append(f"- {code} in semester {semester}.")
            for course, dependencies in recovery["conditional_courses"].items():
                L.append(f"- {course} requires a pass in {', '.join(dependencies)}.")
            for option in recovery.get("summer_alternatives", []):
                method = option["kind"].replace("_", " ")
                L += ["", f"### {option['course']} summer {method} after semester {option['after_semester']}", ""]
                L += _sem_table(kg, option)
                L += [""] + [
                    f"- {course} requires a pass in {', '.join(dependencies)}."
                    for course, dependencies in option["conditional_courses"].items()
                ]
                L += [f"- {course} has no placement. {reason}." for course, reason in option["not_placed"].items()]
    L += ["", "## Every version where the semester plan changed", ""]
    changes = 0
    for a, b in zip(vs, vs[1:]):
        diff = _sem_diff(a["plan"], b["plan"])
        if diff:
            changes += 1
            why = b["delta"].get("trigger_reason", "")
            L += [f"### v{a['v']} -> v{b['v']}: {b['trigger']} ({why})", ""] + diff + [""]
    if not changes:
        L += ["No version changed the semester plan.", ""]
    L += ["## Commands applied after the simulation", ""] + (notes or ["none"])
    (out / f"{sid}_semester_plan.md").write_text("\n".join(L) + "\n")
    # ---- weekly plans: the plan the student faced at the start of week w = last version before day 7w
    W = [f"# Weekly plans: {sid}", ""]
    for w in range(weeks):
        # the first version, then those an answer made before the week began (the commands come after the run)
        before = [vs[0]] + [v for v in vs[1:] if v["event"] is not None and v["event"][0] < w * DAYS_PER_WEEK]
        v = before[-1] if w else vs[0]
        wk = v["plan"]["week"]
        mins = sum(i["minutes"] for b in wk["blocks"] for i in b["items"])
        W += [f"## Week {w + 1} (plan v{v['v']}): {len(wk['blocks'])} topics, {mins} min", ""] + _week_lines(v["plan"]) + [""]
    (out / f"{sid}_weekly_plans.md").write_text("\n".join(W) + "\n")
    # ---- versions
    V = [f"# Every plan version: {sid}", "", "| v | Day | Trigger | Event | Courses | Week topics | Week min | What changed |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for v in vs:
        p = v["plan"]
        ev = f"{v['event'][2]} `{v['event'][1]}` {v['event'][3]:.0f}" if v["event"] else "-"
        day = f"{v['event'][0]:.2f}" if v["event"] else "-"
        wk = p["week"]
        V.append(
            f"| {v['v']} | {day} | {v['trigger']} | {ev} | {sum(len(c) for c in p['semesters'].values())} | "
            f"{len(wk['blocks'])} | {sum(i['minutes'] for b in wk['blocks'] for i in b['items'])} | {_change(v['delta'])} |"
        )
    (out / f"{sid}_versions.md").write_text("\n".join(V) + "\n")
    # ---- checks. Every version was verified when it was saved (a failing one raises PlanInvalid and is not saved);
    # here only the final version is re-checked, against the final profile and beliefs.
    states = st.planning_states(sid)
    bad = verify_plan(vs[-1]["plan"], prof, kg, states, dict(REAL_RULES))
    slot_bad = []
    for v in vs:
        slots = [kg.courses[c].elective_slot for cs in v["plan"]["semesters"].values() for c in cs if kg.courses[c].elective_slot]
        if len(slots) != len(set(slots)):
            slot_bad.append(v["v"])
    early = sorted(  # a DE planned in a semester other than the one its slot belongs to in the programme
        c for s2, cs in vs[-1]["plan"]["semesters"].items() for c in cs
        if kg.courses[c].elective_slot and int(s2) != kg.courses[c].semester
    )
    return dict(
        early_des=early,
        versions=len(vs),
        triggers=Counter(v["trigger"] for v in vs),
        semester_changes=changes,
        verifier_flags=bad,
        slot_violations=slot_bad,
        courses_final=sum(len(c) for c in vs[-1]["plan"]["semesters"].values()),
    )


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", default=DEFAULT_STUDENTS)
    ap.add_argument("--weeks", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--skip-p", type=float, default=0.1)
    ap.add_argument("--forget-h", type=float, default=60.0)
    ap.add_argument("--engine", default="V7_floor_decay", help="a belief-update variant from kt_variants.VARIANTS")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--preset", default="baseline", help="settings.PRESETS: baseline (as before), d017 (the D017 picks) or i502 (d017 plus I-502 #3 and #4)")
    ap.add_argument("--all-branches", action="store_true",
                    help="also run students outside the catalogue's programme; their plans use CSE rules (wrong, a demo only)")
    ap.add_argument("--llm", action="store_true", help="explain plan changes with OpenRouter (key in experiments/prototype_1_3/.env)")
    ap.add_argument("--llm-max-calls", type=int, default=settings.LLM_MAX_CALLS)
    ap.add_argument("--max-minutes", type=float, default=None, help="stop starting new weeks after this many minutes")
    a = ap.parse_args(argv)
    settings.use(a.preset)
    deadline = time.time() + a.max_minutes * 60 if a.max_minutes else None
    llm = None
    if a.llm:
        from experiments.prototype_1_3.llm_openrouter import OpenRouterClient

        llm = OpenRouterClient(max_calls=a.llm_max_calls)
        status = llm.preflight()
        print("LLM preflight:", status)
        if status != "ok":
            raise SystemExit("the LLM is not reachable; fix the key or OPENROUTER_MODEL in experiments/prototype_1_3/.env, or drop --llm")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    rows, summary, narration = [], [], Counter()
    t0 = time.time()
    with V.installed(V.VARIANTS[a.engine]):
        for sid in a.students.split(","):
            p, h = R.read_student(sid)
            prof = R.profile_dict(p, kg, c2l)
            if not a.all_branches and not kg.follows_programme(prof["programme"]):
                print(f"skip {sid}: programme {prof['programme']!r} is not the catalogue's ({kg.programme!r})")
                continue
            truth = R.leaf_truth(h, c2l, leaves, a.seed)
            db = out / f"{sid}_plans.sqlite"
            db.unlink(missing_ok=True)
            st = Store(kg, Calibration(), path=db)
            buddy = Buddy(st, rules=dict(REAL_RULES), llm=llm)
            st.reset_all([prof])
            log = run_student(buddy, sid, truth, a.weeks, a.seed, a.skip_p, a.forget_h, deadline=deadline)
            narration.update(buddy.narration)
            (out / f"{sid}_explanations.jsonl").write_text("\n".join(json.dumps(e) for e in buddy.explanations) + "\n")
            row = score(log)
            row["id"] = sid
            if "stopped_at_week" in log:
                row["stopped_at_week"] = log["stopped_at_week"]
            # commands: they are the only things that re-solve the semester plan
            notes = []
            plan = st.latest_plan(sid)[1]
            # only courses the student may still drop: not compulsory, not registered this semester
            locked = set(st.profile(sid).registered_courses) | set(plan.get("programme", {}).get("required", []))
            planned = [c for cs in plan["semesters"].values() for c in cs if c not in locked]
            des = [c for c in planned if (kg.courses[c].elective_slot or "").startswith("DE-")]
            pick = next(iter(des), next((c for c in planned if kg.courses[c].elective_slot), planned[0] if planned else None))
            if pick:
                buddy.reject_course(sid, pick)
                notes.append(f"- v{st.latest_plan(sid)[0]}: student rejected {pick} ({kg.courses[pick].title})")
            # switch between the two goals the graph maps to skills, so the new goal can actually move the plan
            other = "GOAL_AI" if plan["goal_id"] != "GOAL_AI" else "GOAL_SDE"
            buddy.change_goal(sid, other)
            notes.append(f"- v{st.latest_plan(sid)[0]}: goal changed {plan['goal_id']} -> {other}")
            info = report_student(kg, st, sid, out, a.weeks, notes)
            summary.append((sid, row, info))
            print(sid, json.dumps(row), "versions", info["versions"])
    S = [f"# Full run summary", "", f"{len(summary)} students, {a.weeks} weeks, belief engine {a.engine}, seed {a.seed}, skip {a.skip_p}, forgetting half-life {a.forget_h} days, "
         f"preset {a.preset}, re-plan {settings.ACTIVE['replan']}, LLM {('on, ' + str(llm.calls) + ' calls, ' + str(llm.errors) + ' errors; explanations ' + str(dict(narration))) if llm else 'off'}, graph `{kglib.base_source()['commit']}`, "
         f"{time.time() - t0:.0f}s." + "".join(f" {sid} stopped at week {r['stopped_at_week']} of {a.weeks} (--max-minutes)." for sid, r, _ in summary if "stopped_at_week" in r), "",
         "| Student | Versions | Semester-plan changes | Triggers | Courses (final) | MAE after | MAE prior | Proven | False proven <0.8 | Final-plan verifier flags | DE-slot violations | DEs not in their programme semester |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for sid, r, i in summary:
        S.append(
            f"| {sid} | {i['versions']} | {i['semester_changes']} | {dict(i['triggers'])} | {i['courses_final']} | {r.get('mae_after', '-')} | "
            f"{r.get('mae_prior_on_same_leaves', '-')} | {r.get('proven', '-')} | {r.get('false_proven_0.8', '-')} | {len(i['verifier_flags'])} | {len(i['slot_violations'])} | {len(i['early_des'])} |"
        )
    (out / "summary.md").write_text("\n".join(S) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
