"""Check layer 4 (text, gold parses, semester logs). Exit 0 when every check passes.

Run: python evals/students/check_semester.py
With ENGINE_PATH=<checkout of wbs/5.1-research>, the gold parses are also validated by the app's own
GoalSpec and RuleSpec (app/llm/schemas.py), mapped through catalogues.yaml.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import generate as G  # noqa: E402
import semester as L4  # noqa: E402

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]  # app/llm/schemas.py
NEEDS = {
    "max_credits_per_term": "value", "min_credits_per_term": "value", "max_courses_per_term": "value",
    "max_weekly_hours": "value", "max_online_credits": "value", "no_class_before": "hour", "no_class_after": "hour",
    "no_class_on_day": "day", "avoid_course": "course_code", "require_course": "course_code",
}
CLARIFY_REASONS = {"horizon_out_of_range", "unsupported_goal", "too_many_goals", "unknown_course_code", "no_goal"}
# Words that only the answer key may use. A visible file holding one gives the answer away.
HIDDEN_WORDS = ["mastery", "aptitude", "misconception", "best_journey", "unreachable", "needs_review", "claim_bias",
                "lapse", "edge_case", "hidden", "goal_reachable"]

fails: list[str] = []


def ok(cond: bool, msg: str):
    if not cond:
        fails.append(msg)


def rule_problems(r: dict, codes: set[str]) -> list[str]:
    out = []
    kind = r.get("kind")
    if kind not in NEEDS:
        return [f"unknown rule kind {kind}"]
    params = {k for k in r if k != "kind"}
    if params != {NEEDS[kind]}:
        out.append(f"{kind} needs exactly {NEEDS[kind]}, has {sorted(params)}")
    if "value" in r and not 0 <= r["value"] <= 60:
        out.append(f"{kind} value {r['value']} outside 0..60")
    if "hour" in r and not 0 <= r["hour"] <= 23:
        out.append(f"{kind} hour {r['hour']} outside 0..23")
    if "day" in r and r["day"] not in DAYS:
        out.append(f"unknown day {r['day']}")
    if "course_code" in r and r["course_code"] not in codes:
        out.append(f"course {r['course_code']} not in the catalogue")
    return out


def mentions(text: str, code: str) -> bool:
    return re.search(rf"\b{code}\b", text, re.I) is not None


def check_gold(sid: str, message: str, gold: dict, codes: set[str]):
    g = gold["goal"]
    ok(g["expect"] in ("spec", "clarify"), f"{sid}: goal.expect must be spec or clarify")
    if g["expect"] == "clarify":
        ok(g.get("clarify_reason") in CLARIFY_REASONS, f"{sid}: unknown clarify_reason {g.get('clarify_reason')}")
    else:
        ok(1 <= len(g["journeys"]) <= 3, f"{sid}: a spec needs 1 to 3 goals")
        ok(g["horizon_terms"] is None or 1 <= g["horizon_terms"] <= 8, f"{sid}: horizon outside 1..8 but expect spec")
    for t in g["goal_types"]:
        ok(t in G.GOALS, f"{sid}: unknown goal type {t}")
    for r in gold["rules"]:
        for prob in rule_problems(r, codes):
            fails.append(f"{sid}: {prob}")
    for r in gold["rules"]:
        if "course_code" in r:
            ok(mentions(message, r["course_code"]), f"{sid}: rule names {r['course_code']}, which the message never says")
    for nr in gold.get("not_rules", []):
        ok(nr["span"] in message, f"{sid}: not_rules span not in the message: {nr['span'][:40]}")
    for code in gold.get("must_not_echo", []):
        ok(code not in codes, f"{sid}: must_not_echo {code} is in the catalogue")


def check_with_app_schemas(golds: dict[str, dict], codes: set[str]) -> str:
    """Validate the gold through the app's own Pydantic models, mapped to the app_seed ids. Needs ENGINE_PATH."""
    root = os.environ.get("ENGINE_PATH")
    if not root:
        return "skipped (set ENGINE_PATH to validate against app/llm/schemas.py)"
    sys.path.insert(0, root)
    try:
        from app.llm.schemas import GoalSpec, RuleSpec  # type: ignore
    except Exception as e:  # noqa: BLE001
        return f"skipped (cannot import app.llm.schemas: {e})"
    goal_map = yaml.safe_load((HERE / "catalogues.yaml").read_text(encoding="utf-8"))["targets"]["app_seed"]["goals"]
    n = 0
    for sid, gold in golds.items():
        for r in gold["rules"]:
            try:
                RuleSpec.model_validate(r, context={"course_codes": codes})
                n += 1
            except Exception as e:  # noqa: BLE001
                fails.append(f"{sid}: app RuleSpec rejects {r}: {e}")
        g = gold["goal"]
        ids = [x for t in g["goal_types"] if (x := goal_map.get(t))]
        if g["expect"] == "spec" and ids:
            try:
                GoalSpec.model_validate({"goal_ids": ids, "horizon_terms": g["horizon_terms"] or 4,
                                         "preferred_formats": g["preferred_formats"]}, context={"goal_ids": set(goal_map.values())})
                n += 1
            except Exception as e:  # noqa: BLE001
                fails.append(f"{sid}: app GoalSpec rejects {ids}: {e}")
    return f"{n} rules and goals accepted by app/llm/schemas.py"


def read_events(sid: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO((HERE / "events" / f"{sid}.csv").read_text(encoding="utf-8"))))


def checks_of(rows: list[dict]) -> list[tuple[str, str, float]]:
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["check_id"]:
            by[r["check_id"]].append(r)
    return [(v[0]["card"], v[0]["context"], sum(int(x["correct"]) for x in v) / len(v)) for v in by.values()]


def details(rows: list[dict], bus: str) -> list[dict]:
    return [json.loads(r["detail"]) for r in rows if r["bus"] == bus]


def adp_triggers(ev: dict[str, list[dict]]) -> dict[str, bool | str]:
    """Each ADP case whose trigger is in a student's log: does the fixture's log actually fire it?"""
    def journey(c): return G.CARDS["cards"][c]["journeys"]

    out: dict[str, bool | str] = {}
    out["ADP-01"] = any(ctx == "onboarding_check" and s >= L4.PASS_CHECK and journey(c).get("sde") == "C"
                        for c, ctx, s in checks_of(ev["S025"]))
    out["ADP-02"] = sum(c == "recursion" and s < L4.PASS_CHECK for c, _, s in checks_of(ev["N01"])) >= 2
    prac = [r for r in ev["S029"] if r["context"] == "practice"]

    def slow(win):
        run = best = 0
        for r in win:
            run = run + 1 if r["correct"] == "1" else 0
            best = max(best, run)
        return best < 3 and sum(r["hinted"] == "1" for r in win) >= 5
    out["ADP-03"] = any(slow(prac[i:i + 10]) for i in range(len(prac) - 9))
    out["ADP-04"] = any(d["done_steps"] * 2 <= d["planned_steps"] for d in details(ev["S043"], "step_skipped"))
    out["ADP-05"] = any(d["result"] == "fail" for d in details(ev["S010"], "grade_entered"))
    out["ADP-06"] = any(d["to"] * 2 <= d["from"] for d in details(ev["N02"], "hours_changed"))
    out["ADP-07"] = "not in a student log: the app shows the elective, then the student rejects it"
    out["ADP-08"] = bool(details(ev["S012"], "goal_changed"))

    def proof_rate(rows, j):
        # events.yaml: "proof rate". Here: the share of checks passed on the journey's core cards
        cs = [s >= L4.PASS_CHECK for c, ctx, s in checks_of(rows) if journey(c).get(j) == "C"]
        return sum(cs) / max(1, len(cs)), len(cs)
    sde, des = proof_rate(ev["N03"], "sde"), proof_rate(ev["N03"], "designer")
    out["ADP-09"] = sde[1] >= 2 and des[1] >= 2 and sde[0] >= des[0] + 0.25
    out["ADP-10"] = bool(details(ev["N01"], "exam_near"))
    out["ADP-11"] = "not in a student log: an admin edits the catalogue"
    return out


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    return sxy / (sx * sy) if sx and sy else 0.0


def main() -> int:
    # 1. determinism: a rebuild gives the bytes on disk
    files = L4.build_all()
    drift = [p for p, t in files.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
    ok(not drift, f"{len(drift)} layer-4 files differ from a rebuild (run semester.py): {[str(p.name) for p in drift[:3]]}")
    ok(L4.build_all() == files, "two rebuilds differ")

    profiles = {p["id"]: p for p, _ in L4.load_students()}
    hidden = {p["id"]: h for p, h in L4.load_students()}
    full = set(L4.catalogue())

    # 2. text and gold parses
    golds = {}
    for sid, p in profiles.items():
        msg = yaml.safe_load((HERE / "text" / f"{sid}.yaml").read_text(encoding="utf-8"))["message"]
        gold = yaml.safe_load((HERE / "hidden" / "parse" / f"{sid}.yaml").read_text(encoding="utf-8"))
        check_gold(sid, msg, gold, set(L4.catalogue(p["programme"]["branch"])))
        golds[sid] = gold
        low = msg.lower()
        for w in HIDDEN_WORDS:
            ok(w not in low, f"{sid}: visible message uses the answer-key word {w!r}")
    vp = yaml.safe_load((HERE / "text" / "probes.yaml").read_text(encoding="utf-8"))["probes"]
    hp = yaml.safe_load((HERE / "hidden" / "parse" / "probes.yaml").read_text(encoding="utf-8"))["probes"]
    ok([x["id"] for x in vp] == [x["id"] for x in hp], "probes: visible and hidden ids differ")
    for v, gold in zip(vp, hp):
        check_gold(v["id"], v["message"], gold, full)
        golds[v["id"]] = gold
    n_clarify = sum(g["goal"]["expect"] == "clarify" for g in golds.values())
    reasons = {g["goal"].get("clarify_reason") for g in golds.values()} - {None}
    ok(reasons == CLARIFY_REASONS, f"probes and students must cover every clarify reason; missing {CLARIFY_REASONS - reasons}")
    kinds = {r["kind"] for g in golds.values() for r in g["rules"]}
    ok(kinds == set(NEEDS), f"gold rules must use all 10 rule kinds; missing {set(NEEDS) - kinds}")
    app_note = check_with_app_schemas(golds, full)

    # 3. semester logs
    ev = {sid: read_events(sid) for sid in profiles}
    xs, ys = [], []
    for sid, rows in ev.items():
        ok(list(rows[0]) == L4.COLUMNS if rows else True, f"{sid}: unexpected columns")
        ok([int(r["event_id"]) for r in rows] == list(range(1, len(rows) + 1)), f"{sid}: event ids not 1..n")
        days = [float(r["day"]) for r in rows]
        ok(days == sorted(days), f"{sid}: events out of time order")
        ok(all(0 <= d <= 7 * L4.WEEKS for d in days), f"{sid}: event outside the semester")
        trace = yaml.safe_load((HERE / "hidden" / "trace" / f"{sid}.yaml").read_text(encoding="utf-8"))
        ok(len(trace["weeks"]) == L4.WEEKS, f"{sid}: trace has {len(trace['weeks'])} weeks")
        real = hidden[sid]["real_hours_per_week"] * 60
        mins = defaultdict(float)
        for r in rows:
            if r["context"] == "practice":
                mins[int(float(r["day"]) // 7)] += float(r["time_spent_mins"])
        ok(all(m <= real * 1.8 + 60 for m in mins.values()), f"{sid}: a week's practice time far above real hours")
        for w in trace["lapsed_weeks"]:
            ok(mins.get(w, 0) == 0, f"{sid}: practice in lapsed week {w}")
        # accuracy tracks the hidden truth: per (week, card), share right vs end-of-week mastery
        acc = defaultdict(list)
        for r in rows:
            if r["kind"] == "attempt" and r["context"] != "onboarding_check":
                acc[(int(float(r["day"]) // 7), r["card"])].append(int(r["correct"]))
        for (w, card), v in acc.items():
            if len(v) >= 4 and card in trace["weeks"][w]["mastery"]:
                xs.append(trace["weeks"][w]["mastery"][card])
                ys.append(sum(v) / len(v))
    r_acc = pearson(xs, ys)
    ok(r_acc >= 0.5, f"accuracy vs hidden mastery r={r_acc:.2f}, bar 0.5")
    # students the naive app can work with (a supported goal or fallback), so practice volume follows free time
    active = [s for s, p in profiles.items() if L4.card_queue(L4.lead_journeys(p))]
    n_prac = [sum(r["context"] == "practice" for r in ev[s]) for s in active]
    r_hours = pearson([hidden[s]["real_hours_per_week"] * (1 - hidden[s]["weekly_lapse_prob"]) for s in active], n_prac)
    ok(r_hours >= 0.6, f"practice volume vs real free hours r={r_hours:.2f}, bar 0.6")

    # a backlog must never reach the app as a completed course
    sys.path.insert(0, str(HERE.parents[1]))
    from evals.adapters.app_rows import evidence_rows, target
    for sid, p in profiles.items():
        rows, _ = evidence_rows(p, [], target("app_harness"))
        done = {r["course_code"] for r in rows if r["kind"] == "course_completed"}
        ok(not done & set(p.get("backlogs") or []), f"{sid}: a failed course is sent to the app as completed")

    # logs that go quiet: the naive queue empties before the semester ends, so replay sees no practice after it
    quiet = [s for s in active if not any(r["context"] == "practice" and float(r["day"]) >= 7 * (L4.WEEKS - 4) for r in ev[s])]

    # 4. the ADP cases fire on their fixtures
    adp = adp_triggers(ev)
    for case, v in adp.items():
        if v is not True and not isinstance(v, str):
            fails.append(f"{case}: its fixture's log does not fire the trigger")

    n_ev = sum(len(v) for v in ev.values())
    print(f"  {len(profiles)} semesters, {n_ev} events; accuracy vs hidden mastery r={r_acc:.2f}; "
          f"volume vs real hours r={r_hours:.2f}")
    print(f"  {len(profiles) - len(active)} students have no supported goal (no practice by design); "
          f"{len(quiet)} of {len(active)} others have no practice in the last 4 weeks: {', '.join(quiet) or 'none'}")
    print(f"  {len(golds)} gold parses ({len(vp)} probes; {n_clarify} expect a clarifying question); app schemas: {app_note}")
    print("  ADP triggers in logs: " + ", ".join(f"{k} {'yes' if v is True else ('NO' if v is False else 'n/a')}"
                                                 for k, v in adp.items()))
    for f in fails:
        print(f"  FAIL  {f}")
    print("PASS" if not fails else f"FAIL ({len(fails)})")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
