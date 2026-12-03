"""p1.1 C1: behaviour patterns for the console (code only, no model).

Per student and for the cohort, from two logs: the evidence log (every graded answer, on the simulated clock; seed
students have it) and `p1_events` (behaviour.py: seconds, hints, "don't know", sessions and a real wall-clock time;
only students who used the app have it). A number that needs `p1_events` is None with a count of 0 for a student who
has none: "no data" is never shown as 0%.

A pattern label comes from plain rules, in this order, and the rule that fired is returned with its numbers:
  No answers yet, Away, Fast wrong answers (guessing), Leans on hints, Crams before a gap, Steady, Too few answers, Mixed.
"""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import datetime

from fastapi import APIRouter, HTTPException

from prototype.api import db
from prototype.api.engine import World, world

router = APIRouter(tags=["admin console"])  # mounted under /api/admin by admin.router

AWAY_DAYS = 7  # no answer for a week
FAST_SECONDS = 8  # a wrong answer this quick is a guess
GUESS_SHARE, GUESS_MIN = 0.3, 3
HINT_SHARE, HINT_MIN = 0.4, 5
CRAM_TOP_DAYS, CRAM_SHARE, CRAM_MIN, CRAM_SPAN = 2, 0.6, 10, 7
STEADY_MAX_GAP, STEADY_MIN_WEEKS = 3, 2
MIN_ANSWERS = 5

RULES = {
    "No answers yet": "No graded answers on record.",
    "Away": f"No answer for {AWAY_DAYS} days or more.",
    "Fast wrong answers (guessing)": f"At least {GUESS_MIN} wrong answers in {FAST_SECONDS} seconds or less, and they are "
                                     f"{GUESS_SHARE:.0%} or more of the answers that were timed.",
    "Leans on hints": f"{HINT_SHARE:.0%} or more of at least {HINT_MIN} answers used a hint.",
    "Crams before a gap": f"{CRAM_MIN} or more answers, {CRAM_SHARE:.0%} or more of them on {CRAM_TOP_DAYS} days, "
                          f"and the answers span {CRAM_SPAN} days or more.",
    "Steady": f"Answers in {STEADY_MIN_WEEKS} or more weeks, and never more than {STEADY_MAX_GAP} days between active days.",
    "Too few answers": f"Fewer than {MIN_ANSWERS} answers, too few to call a pattern.",
    "Mixed": "None of the other rules fit.",
}
LABEL_ORDER = list(RULES)


def _run(flags: list[bool]) -> int:
    best = cur = 0
    for ok in flags:
        cur = cur + 1 if ok else 0
        best = max(best, cur)
    return best


def _topic(item: str | None) -> str | None:
    if item and "__" in item:
        return item.rsplit("__", 1)[1]
    return None


def _share(n: int, d: int) -> dict:
    return {"value": round(n / d, 3) if d else None, "count": d}


def label_for(m: dict) -> dict:
    """The rules, in order, over a student's numbers `m` (from `metrics`). Returns {label, rule, why}."""
    n = m["answers"]["count"]
    timed = m["seconds_count"]
    hints = m["hint_rate"]
    if n == 0:
        lab, why = "No answers yet", "0 answers"
    elif m["days_away"] is not None and m["days_away"] >= AWAY_DAYS:
        lab, why = "Away", f"last answer {m['days_away']:.0f} days ago"
    elif m["fast_wrong"] >= GUESS_MIN and timed and m["fast_wrong"] / timed >= GUESS_SHARE:
        lab, why = "Fast wrong answers (guessing)", f"{m['fast_wrong']} of {timed} timed answers were wrong in {FAST_SECONDS} s or less"
    elif hints["value"] is not None and hints["count"] >= HINT_MIN and hints["value"] >= HINT_SHARE:
        lab, why = "Leans on hints", f"{hints['value']:.0%} of {hints['count']} answers used a hint"
    elif n >= CRAM_MIN and m["span_days"] >= CRAM_SPAN and m["top_days_share"] >= CRAM_SHARE:
        lab, why = "Crams before a gap", f"{m['top_days_share']:.0%} of {n} answers on {CRAM_TOP_DAYS} days, over {m['span_days']:.0f} days"
    elif m["active_weeks"] >= STEADY_MIN_WEEKS and m["max_gap_days"] <= STEADY_MAX_GAP:
        lab, why = "Steady", f"answers in {m['active_weeks']} weeks, longest gap {m['max_gap_days']:.0f} days"
    elif n < MIN_ANSWERS:
        lab, why = "Too few answers", f"{n} answers"
    else:
        lab, why = "Mixed", f"{n} answers"
    return {"label": lab, "rule": RULES[lab], "why": why}


def metrics(events: list, beh: list[dict], clock: float) -> dict:
    """Every pattern number for one student. `events` are EvidenceEvents (the evidence log, simulated days);
    `beh` are p1_events rows (answers carry seconds, hints, "don't know"; sessions carry a session id)."""
    ev = sorted(events, key=lambda e: (e.timestamp_days, e.event_id))
    n = len(ev)
    ok = [e.raw_score >= 50 for e in ev]
    days = sorted({int(e.timestamp_days) for e in ev})
    per_day: dict[int, list[bool]] = defaultdict(list)
    for e, c in zip(ev, ok):
        per_day[int(e.timestamp_days)].append(c)
    acc = [{"day": d, "value": round(sum(v) / len(v), 3), "count": len(v)} for d, v in sorted(per_day.items())]
    answers_by_day = [{"day": d, "value": len(v)} for d, v in sorted(per_day.items())]
    gaps = [b - a for a, b in zip(days, days[1:])]
    weeks = sorted({d // 7 for d in days})
    # sessions per week: real sessions when there are any, else the distinct days with answers
    sess = defaultdict(set)
    for b in beh:
        if b["kind"] == "session_started" and b["session_id"]:
            sess[int(b["t_days"]) // 7].add(b["session_id"])
    basis = "sessions"
    if not sess:
        basis = "active days"
        for d in days:
            sess[d // 7].add(d)
    spw = [{"day": wk * 7, "value": len(v)} for wk, v in sorted(sess.items())]
    ans = [b for b in beh if b["kind"] == "answer_given" and not (b["data"] or {}).get("onboarding")]
    secs = [float(b["data"]["seconds"]) for b in ans if (b["data"] or {}).get("seconds")]
    fast_wrong = sum(1 for b in ans if (b["data"] or {}).get("seconds") and not b["data"].get("correct", True)
                     and float(b["data"]["seconds"]) <= FAST_SECONDS)
    hist = Counter(b["created_at"].hour for b in beh if b["kind"] == "answer_given" and isinstance(b.get("created_at"), datetime))
    # topics switched per session (or per active day when there are no sessions)
    groups: dict = defaultdict(list)
    for b in ans:
        topic = _topic((b["data"] or {}).get("item"))
        if topic:
            groups[b["session_id"] or f"day{int(b['t_days'])}"].append(topic)
    if not groups:
        by_day: dict = defaultdict(list)
        for e in ev:
            by_day[int(e.timestamp_days)].append(e.node_id)
        groups = by_day
    switches = [sum(1 for a, b in zip(t, t[1:]) if a != b) for t in groups.values()]
    top = sum(c for _, c in Counter({d: len(v) for d, v in per_day.items()}).most_common(CRAM_TOP_DAYS))
    last = ev[-1].timestamp_days if ev else None
    out = {
        "answers": {"count": n},
        "accuracy_by_day": acc, "answers_by_day": answers_by_day, "sessions_per_week": {"basis": basis, "series": spw},
        "hours": [{"hour": h, "value": hist.get(h, 0)} for h in range(24)] if hist else [],
        "hours_count": sum(hist.values()),
        "median_seconds": round(statistics.median(secs), 1) if secs else None, "seconds_count": len(secs),
        "hint_rate": _share(sum(1 for b in ans if int((b["data"] or {}).get("hints") or 0) > 0), len(ans)),
        "dont_know_rate": _share(sum(1 for b in ans if (b["data"] or {}).get("dont_know")), len(ans)),
        "longest_run": _run(ok),
        "topics_switched_per_session": {"value": round(statistics.mean(switches), 2) if switches else None,
                                        "count": len(switches), "basis": "sessions" if any(b["kind"] == "session_started" for b in beh) else "active days"},
        "days_away": round(clock - last, 1) if last is not None else (round(clock, 1) if clock else None),
        "fast_wrong": fast_wrong, "span_days": (days[-1] - days[0] + 1) if days else 0,
        "top_days_share": round(top / n, 3) if n else 0.0, "active_weeks": len(weeks),
        "max_gap_days": max(gaps) if gaps else 0, "active_days": len(days),
    }
    out["pattern"] = label_for(out)
    return out


def _behaviour_by_student(w: World) -> dict[str, list[dict]]:
    """p1_events per student. Onboarding answers sit under the draft id; map them to the student, and drop copies."""
    with db.cursor() as cur:
        cur.execute("SELECT id, student_id FROM p1_onboarding WHERE student_id IS NOT NULL")
        draft = {r["id"]: r["student_id"] for r in cur.fetchall()}
        cur.execute("SELECT student_id, session_id, t_days, kind, data, created_at FROM p1_events ORDER BY id")
        rows = cur.fetchall()
    out: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        sid = draft.get(r["student_id"], r["student_id"])
        if "~" not in sid:
            out[sid].append(dict(r))
    return out


def _tags(w: World, sid: str, tagged: set[str]) -> str:
    return "Session" if sid in tagged else ("Simulated" if w.is_seed(sid) else "Onboarded")


def student_metrics(w: World, sid: str, beh: dict[str, list[dict]] | None = None) -> dict:
    beh = _behaviour_by_student(w) if beh is None else beh
    return metrics(w.store.events(sid), beh.get(sid, []), w.clock(sid))


@router.get("/patterns")
def cohort_patterns() -> dict:
    """How the cohort studies: each student's pattern label, the label distribution, and cohort series for charts."""
    from prototype.api import admin

    w = world()
    ids = w.student_ids
    beh = _behaviour_by_student(w)
    tagged = admin._tagged_sessions()
    rows, acc, by_day, hours = [], defaultdict(lambda: [0, 0]), defaultdict(int), Counter()
    med, hint_n, hint_d, dk_n, dk_d = [], 0, 0, 0, 0
    for sid in ids:
        m = student_metrics(w, sid, beh)
        for p in m["accuracy_by_day"]:
            acc[p["day"]][0] += round(p["value"] * p["count"])
            acc[p["day"]][1] += p["count"]
        for p in m["answers_by_day"]:
            by_day[p["day"]] += p["value"]
        for p in m["hours"]:
            hours[p["hour"]] += p["value"]
        if m["median_seconds"] is not None:
            med.append(m["median_seconds"])
        hint_n += round((m["hint_rate"]["value"] or 0) * m["hint_rate"]["count"])
        hint_d += m["hint_rate"]["count"]
        dk_n += round((m["dont_know_rate"]["value"] or 0) * m["dont_know_rate"]["count"])
        dk_d += m["dont_know_rate"]["count"]
        rows.append({"student": sid, "label": admin.label_of(w, sid), "tag": _tags(w, sid, tagged),
                     "pattern": m["pattern"]["label"], "rule": m["pattern"]["rule"], "why": m["pattern"]["why"],
                     "answers": m["answers"]["count"], "longest_run": m["longest_run"], "days_away": m["days_away"],
                     "median_seconds": m["median_seconds"], "hint_rate": m["hint_rate"],
                     "dont_know_rate": m["dont_know_rate"]})
    n = len(ids)
    dist = Counter(r["pattern"] for r in rows)
    labels = [{"label": k, "rule": RULES[k], "count": dist.get(k, 0), "of": n} for k in LABEL_ORDER]
    sim = sum(1 for s in ids if w.is_seed(s))
    top = max(labels, key=lambda x: x["count"]) if n else None
    total = sum(by_day.values())
    return {
        "title": "How does the cohort study?", "tag": "Simulated" if sim == n else "Mixed",
        "line": (f"{n} students, {total} answers. Most common pattern: {top['label'].lower()} ({top['count']} of {n})."
                 if n and total else f"{n} students, no answers yet."),
        "students": {"count": n, "simulated": sim, "tag": "Simulated" if sim == n else "Mixed"},
        "labels": labels, "rows": rows,
        "cohort": {
            "accuracy_by_day": [{"day": d, "value": round(c[0] / c[1], 3), "count": c[1]} for d, c in sorted(acc.items()) if c[1]],
            "answers_by_day": [{"day": d, "value": v} for d, v in sorted(by_day.items())],
            "hours": [{"hour": h, "value": hours.get(h, 0)} for h in range(24)] if hours else [],
            "median_seconds": {"value": round(statistics.median(med), 1) if med else None, "count": len(med)},
            "hint_rate": _share(hint_n, hint_d), "dont_know_rate": _share(dk_n, dk_d),
        },
        "empty": None if total else "No answers yet. Patterns appear as students answer.",
    }


@router.get("/patterns/{sid}")
def student_patterns(sid: str) -> dict:
    from prototype.api import admin

    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    m = student_metrics(w, sid)
    tag = _tags(w, sid, admin._tagged_sessions())
    pat = m["pattern"]
    return {"title": "How does this student study?", "student": sid, "label": admin.label_of(w, sid), "tag": tag,
            "students": {"count": 1, "tag": tag},
            "line": f"{pat['label']}: {pat['why']}.", "pattern": pat, "metrics": {k: v for k, v in m.items() if k != "pattern"},
            "empty": None if m["answers"]["count"] else "No answers yet."}
