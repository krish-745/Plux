"""E1 and E2: the onboarding check and the first plan, on every synthetic student (prototype 1.1, W5).

Each synthetic student goes through the real onboarding routes (in-process, a separate database), answering the
check the way a simulated student with that student's hidden mastery would. Then:

- E1, does the check help? The engine's belief after onboarding is compared with the hidden truth, against the
  belief the app would have with no check (same profile, same claims, no answers). Scored on the topics the check
  actually asked about, and on every goal topic of the checked subjects.
- E2, is the first plan sound? It saved (the engine refuses an invalid plan), plans no passed course again, and
  fits the student's weekly hours.

Kept independent of what it measures (I-501's lesson):
- The answerer is the engine simulator's own response model (real_run.p_correct with its guessing floor and its own
  hashed item difficulty), not the check's 3PL model or the graph's difficulty rank.
- Truth is taken before the check, and this answerer doesn't learn while answering, so truth doesn't drift.
- Hidden truth exists for 8 cards; every other topic is the student's general ability plus noise (realdata.leaf_truth).
  So E1 mostly measures how well the check reads general ability. It says so in the output.
"""

from __future__ import annotations

import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDENTS = ROOT / "evals" / "students"


def _rmse(pairs: list[tuple[float, float]]) -> float | None:
    return round(math.sqrt(sum((a - b) ** 2 for a, b in pairs) / len(pairs)), 4) if pairs else None


def _spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None

    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2.0
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 3) if den else None


def _response(item_id: str, fmt: str, options: list | None, right: bool):
    from prototype.api import kg_read

    key, _ = kg_read.key_for(kg_read.question_id(item_id))
    if fmt == "mcq":
        return next(iter(key.correct)) if right else next(i for i in range(len(options)) if i not in key.correct)
    if fmt == "msq":
        return sorted(key.correct) if right else ([i for i in range(len(options)) if i not in key.correct][:1] or [0])
    return str(key.correct) if right else str(float(key.correct) + 1000)


def run_student(client, sid: str, seed: int = 0) -> dict:
    """One synthetic student through onboarding. Returns the per-student result (no student text, ids only)."""
    from experiments.prototype_1_3 import real_run, realdata as R
    from experiments.prototype_1_3.schemas import StudentProfile

    from prototype.api import onboarding
    from prototype.api.engine import world

    w = world()
    sub = "named" if sid.startswith("N") else "profiles"
    prof = R.load_yaml(STUDENTS / sub / f"{sid}.yaml")
    hidden = R.load_yaml(STUDENTS / "hidden" / f"{sid}.yaml")
    truth = R.leaf_truth(hidden, w.c2l, sorted(w.kg.micro), seed)
    sem = int(prof["semester"])
    goal = R.TYPE_GOAL[prof["goal"]["type"]]
    mapped = bool(w.kg.goals[goal].targets)

    aliases = R.load_aliases()
    done = {aliases.get(c["code"], c["code"]) for c in prof["courses_completed"]
            if c.get("grade_point") is None or c["grade_point"] >= R.O.PASS_GRADE_POINT}
    cores = onboarding.past_cores(w, sem)
    not_passed = [c["code"] for c in cores if c["code"] not in done]

    d = client.post("/api/onboarding").json()["id"]

    def put(step, value):
        r = client.patch(f"/api/onboarding/{d}", json={"step": step, "value": value})
        assert r.status_code == 200, (sid, step, r.text)

    put("consent", {"adult": True, "store_answers": True})
    put("who", {"name": "Student"})
    # grades and CGPA come from the student's own transcript; only v2 reads them (v1 ignores the two fields)
    core_codes = {x["code"] for x in cores}
    grades = {}
    for c in prof["courses_completed"]:
        code = aliases.get(c["code"], c["code"])
        if c.get("grade_point") is not None and code in core_codes:
            grades[code] = float(c["grade_point"])
    cg = (prof.get("cgpa") or {}).get("value")
    put("background", {"programme": w.kg.programme, "semester": sem, "not_passed": not_passed, "grades": grades,
                       "cgpa": float(cg) if cg is not None else None})
    put("goals", {"lead": goal, "others": []})
    plan_goal = goal if mapped else "GOAL_SDE"
    if not mapped:
        put("sharpen", {"choice": plan_goal})
    # claims: a simulated student claims what they think they know, a little optimistically (students overrate
    # their prerequisites: Skycak, "It's easy to think you know the prerequisites"). Up to three.
    subs = onboarding.subjects(w, plan_goal)[: onboarding.SUBJECTS_SHOWN]
    targets = w.kg.goals[plan_goal].targets
    sense = []
    for s in subs:
        if s["code"] in done:
            continue
        tops = [m for m, dep in w.kg.courses[s["code"]].teaches.items() if dep >= 0.5 and m in targets]
        if tops:
            sense.append((statistics.fmean(truth[m] for m in tops) + 0.10, s["code"]))
    sense.sort(reverse=True)
    claims = {c: ("comfortable" if v >= 0.6 else "a_little") for v, c in sense[:3] if v >= 0.4}
    put("claims", {"levels": claims})

    asked = []
    rng_key = f"{sid}-{seed}"
    for _ in range(20):
        q = client.post(f"/api/onboarding/{d}/check/next").json()
        if q["done"]:
            break
        it = q["question"]
        micro = w.kg.resources[it["item_id"]].micro
        p = real_run.p_correct(truth[micro], real_run.difficulty_of(it["item_id"]))
        right = random.Random(f"{rng_key}-{it['item_id']}").random() < p
        r = client.post(f"/api/onboarding/{d}/check/answer",
                        json={"item_id": it["item_id"], "response": _response(it["item_id"], it["format"],
                                                                             it["options"], right), "seconds": 40})
        assert r.status_code == 200, (sid, r.text)
        asked.append({"subject": q["subject"]["code"], "micro": micro, "correct": r.json()["correct"]})
    hours = float(prof["constraints"]["hours_per_week"]["value"])
    put("time", {"hours_per_week": max(1.0, min(40.0, hours)), "session_minutes": 30, "learn_by": ["short_video"]})
    put("voice", {"voice": "brief"})

    draft = onboarding._load(d)
    fin = client.post(f"/api/onboarding/{d}/finish")
    out = {"sid": sid, "goal": goal, "plan_goal": plan_goal, "mapped": mapped, "semester": sem,
           "claims": len(claims), "questions": len(asked), "right": sum(a["correct"] for a in asked),
           "finished": fin.status_code == 200}
    if fin.status_code != 200:
        out["error"] = fin.text[:300]
        return out
    new = fin.json()["student_id"]
    rv = fin.json()["reveal"]

    # E1: belief with the check against belief without it
    after = w.states(new)
    facts = draft["facts"]
    base_prof, _ = onboarding.build_profile(w, facts, {}, "BASELINE")
    before = w.store.priors(StudentProfile(**base_prof))
    # the v1 starting point (no grades read), so a v2 run also shows its total gain over what v1 starts from
    v1_prof, _ = onboarding.build_profile(w, facts, {}, "BASELINE", version=1)
    before_v1 = w.store.priors(StudentProfile(**v1_prof))
    tested = sorted({a["micro"] for a in asked})
    subject_topics = sorted({m for s in rv["checked"] for m, dep in w.kg.courses[s["code"]].teaches.items()
                             if dep >= 0.5 and m in targets})
    out["e1"] = {
        "tested_n": len(tested),
        "tested_rmse_check": _rmse([(after[m].predicted_mean, truth[m]) for m in tested]),
        "tested_rmse_none": _rmse([(before[m].predicted_mean, truth[m]) for m in tested]),
        "tested_rmse_none_v1start": _rmse([(before_v1[m].predicted_mean, truth[m]) for m in tested]),
        "subject_n": len(subject_topics),
        "subject_rmse_check": _rmse([(after[m].predicted_mean, truth[m]) for m in subject_topics]),
        "subject_rmse_none": _rmse([(before[m].predicted_mean, truth[m]) for m in subject_topics]),
        "subject_rmse_none_v1start": _rmse([(before_v1[m].predicted_mean, truth[m]) for m in subject_topics]),
        "subjects": [{"code": s["code"], "chance": s["chance"], "level": s["level"],
                      "truth": round(statistics.fmean(truth[m] for m, dep in w.kg.courses[s["code"]].teaches.items()
                                                      if dep >= 0.5 and m in targets), 4)}
                     for s in rv["checked"]],
    }
    # E2: the first plan
    semp = client.get(f"/api/students/{new}/plan/semester").json()
    week = client.get(f"/api/students/{new}/plan/week").json()
    planned = {c["code"] for s in semp["semesters"] for c in s["courses"]}
    out["e2"] = {
        "replanned_passed": sorted(planned & set(semp["completed"])),
        "week_minutes": week.get("minutes"),
        "hours": hours,
        "fits_hours": (week.get("minutes") or 0) <= 60 * max(1.0, min(40.0, hours)) + 1,
        "semesters": len(semp["semesters"]),
    }
    return out


def summarise(rows: list[dict]) -> dict:
    ok = [r for r in rows if r.get("finished")]
    e1 = [r["e1"] for r in ok if r.get("e1")]
    tested_pairs = [(x["tested_rmse_check"], x["tested_rmse_none"]) for x in e1 if x["tested_rmse_check"] is not None]
    subj_pairs = [(x["subject_rmse_check"], x["subject_rmse_none"]) for x in e1 if x["subject_rmse_check"] is not None]
    subs = [s for x in e1 for s in x["subjects"]]
    qs = [r["questions"] for r in ok]
    e2 = [r["e2"] for r in ok]
    mean = lambda v: round(statistics.fmean(v), 4) if v else None  # noqa: E731
    out = {
        "students": len(rows),
        "finished": len(ok),
        "unmapped_goal_swapped": sum(1 for r in rows if not r["mapped"]),
        "questions_median": statistics.median(qs) if qs else None,
        "questions_max": max(qs) if qs else None,
        "checked_students": sum(1 for r in ok if r["questions"]),
        "e1_tested_rmse_check": mean([a for a, _ in tested_pairs]),
        "e1_tested_rmse_none": mean([b for _, b in tested_pairs]),
        "e1_tested_better_share": round(sum(a < b for a, b in tested_pairs) / len(tested_pairs), 3) if tested_pairs else None,
        "e1_tested_rmse_none_v1start": mean([x["tested_rmse_none_v1start"] for x in e1 if x["tested_rmse_check"] is not None]),
        "e1_subject_rmse_none_v1start": mean([x["subject_rmse_none_v1start"] for x in e1 if x["subject_rmse_check"] is not None]),
        "e1_subject_rmse_check": mean([a for a, _ in subj_pairs]),
        "e1_subject_rmse_none": mean([b for _, b in subj_pairs]),
        "e1_subject_chance_vs_truth_spearman": _spearman([s["chance"] for s in subs], [s["truth"] for s in subs]),
        "e1_subjects_scored": len(subs),
        "e2_finished_share": round(len(ok) / len(rows), 3) if rows else None,
        "e2_replanned_passed": sum(len(x["replanned_passed"]) for x in e2),
        "e2_fits_hours_share": round(sum(x["fits_hours"] for x in e2) / len(e2), 3) if e2 else None,
        "note": "Hidden truth exists for 8 cards; other topics are general ability plus noise, so E1 mostly scores "
                "how well the check reads general ability. The answerer is the engine simulator's own model.",
    }
    out["bars"] = {
        "E1 the check moves belief toward truth on the topics it asked (RMSE lower than with no check)":
            out["e1_tested_rmse_check"] is not None and out["e1_tested_rmse_check"] < out["e1_tested_rmse_none"],
        # The bar in the approved plan. Kept even while it fails, so a weaker bar never passes silently.
        "E1 plan bar: RMSE on the asked topics at least 20% lower than with no check":
            out["e1_tested_rmse_check"] is not None
            and out["e1_tested_rmse_check"] <= 0.8 * out["e1_tested_rmse_none"],
        "E1 at most 8 questions for anyone": out["questions_max"] is not None and out["questions_max"] <= 8,
        "E2 every student finishes onboarding with a saved plan": len(ok) == len(rows),
        "E2 no passed course is planned again": out["e2_replanned_passed"] == 0,
        "E2 every first week fits the student's hours": out["e2_fits_hours_share"] == 1.0,
    }
    return out
