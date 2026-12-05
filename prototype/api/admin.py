"""p1.1 C1: the console behind /admin (Part 8 section E). One router, five views, each a question.

V1 Who needs attention? V2 What happened to this student, and why? V3 Does the plan react the right way?
V6 Did the last change make things better or worse? V7 Do the lead's situations behave?

Rules for every view (Part 8 E): the one plain line is written here, by code, from the data; every number carries
its count and a tag (Simulated for seed students, Session for a teammate's tagged session, Onboarded otherwise);
nothing here calls a model. Anything that moves a student does it on a throwaway copy that is deleted again, so the
original student is never changed. The hidden truth of simulated students is read here, for the console only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from experiments.prototype_1_3 import realdata as R
from prototype.api import admin_edit, admin_turns, behaviour, course_changes, db, feedback, flags, goal_graphs, patterns, reasons, views
from prototype.api.config import ROOT
from prototype.api.engine import World, world
from prototype.api.explain import goal_name, topic_name

router = APIRouter(prefix="/api/admin", tags=["admin console"])
router.include_router(admin_edit.router)  # PS 6.1: edits that take effect, and their audit log
router.include_router(course_changes.router)  # 6.5: new courses, material and course-data changes, as change sets
router.include_router(admin_turns.router)  # T254: the agent's turns for one student
router.include_router(patterns.router)  # how students study

AWAY_DAYS = 7  # "away past their limit": no answer for a week
STUCK_TRIES = 4  # many tries ...
STUCK_RUN = 3  # ... and never three right in a row
WRONG_BELOW = 0.5  # hidden truth under this: the student doesn't know the topic
HIDDEN = ROOT / "evals" / "students" / "hidden"
OUT = ROOT / "evals" / "out"
EVALS_MAIN = ROOT / "evals" / "__main__.py"  # not in the Docker image
NEEDS_HIDDEN = "needs hidden truth (dev only)"

# Part 8 E's label table: the plain label on screen, the engine's term for the tooltip
LABELS = {
    "no_plan": ("No plan", "The student has no plan, or the week in it is empty."),
    "stuck": ("Stuck: many tries, no run of right answers", "wheel-spin (T2)"),
    "no_reason": ("Plan changed with no reason", "A plan version saved with no trigger. This must be 0 (E12)."),
    "wrongly_proven": ("Marked proven but doesn't know it", "false-Proven (E9). Simulated students only: the hidden truth says the topic isn't known."),
    "away": ("Away past their limit", f"No answer for {AWAY_DAYS} days or more."),
    "not_this": ("Said a change wasn't right", "A \"Not this\" tap on a plan change (S5)."),
    "flagged": ("Has a question held out", "A flag on a generated question holds it out of her evidence until it is cleared (S6)."),
}
SEVERITY = ["no_plan", "wrongly_proven", "no_reason", "stuck", "away", "flagged", "not_this"]


def _w() -> World:
    """The world, after reading what the database viewer changed since the last look (admin_edit.sync)."""
    w = world()
    admin_edit.sync(w)
    return w


def cohort_tag(w: World) -> str:
    """Simulated when every student is a seed student, Mixed when onboarded students are in the count."""
    return "Simulated" if all(w.is_seed(s) for s in w.student_ids) else "Mixed"


def is_copy(sid: str | None) -> bool:
    """A throwaway copy of a student (ids contain "~"): never listed, never counted."""
    return bool(sid) and "~" in sid


def real_only(rows: list[dict], key: str = "student_id") -> list[dict]:
    return [r for r in rows if not is_copy(r.get(key))]


def _known(sid: str) -> World:
    w = _w()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return w


def tag_for(w: World, sid: str, tagged: set[str]) -> str:
    if sid in tagged:
        return "Session"
    return "Simulated" if w.is_seed(sid) else "Onboarded"


def _tagged_sessions() -> set[str]:
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT student_id FROM p1_sessions WHERE test_tag IS NOT NULL")
        return {r["student_id"] for r in cur.fetchall() if not is_copy(r["student_id"])}


def label_of(w: World, sid: str) -> str:
    """"CS year 2 · 6 h/week · goal: SDE", with the id kept small beside it (Part 4 P1 #9)."""
    p = w.profile(sid)
    return f"{p.programme.upper()} year {p.year} · {p.weekly_hours_available:g} h/week · goal: {goal_name(p.goal_id)}"


# ---------------------------------------------------------------- copies (never the original)

_LIVE: set[str] = set()


def _copy(w: World, sid: str, tag: str) -> str:
    """A throwaway copy of a student (Part 4 §4.3 moved this into World.copy so every caller shares one version)."""
    return w.copy(sid, tag)


def _drop(w: World, cid: str) -> None:
    w.drop(cid)


def _week(w: World, sid: str) -> list[dict]:
    _, plan = w.latest(sid)
    return [{"topic": b["micro"], "name": topic_name(b["micro"]), "minutes": round(sum(i["minutes"] for i in b["items"])),
             "why": reasons.block_words(b["reason"])} for b in plan.get("week", {}).get("blocks", [])]


# ---------------------------------------------------------------- V1: who needs attention?

_TRUTH: dict[tuple[str, str], dict[str, float] | None] = {}


def hidden_available() -> bool:
    """The eval students' hidden truth is dev only: the Docker image leaves it out."""
    return HIDDEN.is_dir() and any(HIDDEN.glob("*.yaml"))


def _hidden_truth(w: World, sid: str) -> dict[str, float] | None:
    """The truth of a simulated student, read once per student (and per folder) and kept."""
    key = (str(HIDDEN), sid)
    if key not in _TRUTH:
        f = HIDDEN / f"{sid}.yaml"
        try:
            _TRUTH[key] = R.leaf_truth(R.load_yaml(f), w.c2l, sorted(w.kg.micro), 0) if w.is_seed(sid) and f.exists() else None
        except Exception:  # noqa: BLE001 - an unreadable file means no truth, not a failed page
            _TRUTH[key] = None
    return _TRUTH[key]


def _runs(scores: list[bool]) -> int:
    best = cur = 0
    for ok in scores:
        cur = cur + 1 if ok else 0
        best = max(best, cur)
    return best


def _problems(w: World, sid: str) -> list[tuple[str, str]]:
    """Every problem this student has, as (kind, one plain reason). Code only, no model."""
    out: list[tuple[str, str]] = []
    latest = w.store.latest_plan(sid)
    if latest is None or not latest[1].get("week", {}).get("blocks"):
        out.append(("no_plan", "No plan this week" if latest else "No plan yet"))
    # a NO_TRIGGER version caused by answers has a trigger event; only one with neither a trigger nor an event is unexplained
    bare = [r[0] for r in w.store.db.execute(
        "SELECT version FROM plan_versions WHERE student_id=? AND version > 1 AND trigger='NO_TRIGGER' "
        "AND trigger_event_id IS NULL ORDER BY version", (sid,))]
    if bare:
        out.append(("no_reason", f"Plan changed {len(bare)} time{'s' if len(bare) != 1 else ''} with no reason (version {bare[0]})"))
    events = w.store.events(sid)
    states = w.store.states(sid)
    by_topic: dict[str, list[bool]] = {}
    for e in events:
        by_topic.setdefault(e.node_id, []).append(e.raw_score >= 50)
    for topic, seq in by_topic.items():
        if len(seq) >= STUCK_TRIES and _runs(seq) < STUCK_RUN and not states[topic].proficiency_demonstrated:
            out.append(("stuck", f"Stuck on {topic_name(topic)}: {len(seq)} tries, no run of {STUCK_RUN} right"))
            break
    truth = _hidden_truth(w, sid)
    if truth:
        wrong = [t for t, s in states.items() if s.proficiency_demonstrated and truth.get(t, 1.0) < WRONG_BELOW]
        if wrong:
            out.append(("wrongly_proven", f"Marked proven but doesn't know {topic_name(wrong[0])}"
                        + (f" and {len(wrong) - 1} more" if len(wrong) > 1 else "")))
    last = max((e.timestamp_days for e in events), default=0.0)
    gap = w.clock(sid) - last
    if gap >= AWAY_DAYS:
        out.append(("away", f"Away: no answer for {gap:.0f} days" if events else f"Away: no answer in {gap:.0f} days"))
    return out


@router.get("/attention")
def attention() -> dict:
    """V1. One row per student with a problem, worst first, one reason per row."""
    w = _w()
    tagged = _tagged_sessions()
    ids = w.student_ids
    with db.cursor() as cur:
        cur.execute("SELECT student_id, count(*) n FROM p1_change_feedback WHERE verdict='not_this' GROUP BY student_id")
        not_this = {r["student_id"]: r["n"] for r in cur.fetchall() if not is_copy(r["student_id"])}
    fl_all = real_only(flags.review_list()["flags"])
    held = {r["student_id"] for r in fl_all if r["status"] == "held"}
    rows, counts = [], {k: 0 for k in SEVERITY}
    for sid in ids:
        probs = _problems(w, sid)
        if sid in held:
            probs.append(("flagged", "A flagged question is held out of her evidence"))
        if not_this.get(sid):
            probs.append(("not_this", f"Tapped \"Not this\" on {not_this[sid]} plan change{'s' if not_this[sid] != 1 else ''}"))
        if not probs:
            continue
        probs.sort(key=lambda p: SEVERITY.index(p[0]))
        for k, _ in probs:
            counts[k] += 1
        kind, reason = probs[0]
        rows.append({"student": sid, "label": label_of(w, sid), "tag": tag_for(w, sid, tagged), "kind": kind,
                     "kind_label": LABELS[kind][0], "reason": reason, "more": len(probs) - 1,
                     "rank": SEVERITY.index(kind)})
    rows.sort(key=lambda r: (r["rank"], r["student"]))
    sim = sum(1 for s in ids if w.is_seed(s))
    n = len(ids)
    line = (f"{len(rows)} of {n} students need a look: "
            + ", ".join(f"{counts[k]} {LABELS[k][0].lower()}" for k in SEVERITY if counts[k]) + "."
            ) if rows else f"All {n} students look fine right now."
    fb = feedback.summary()
    fb_rows = real_only(feedback.admin_feedback()["rows"])
    hidden = hidden_available()
    return {
        "title": "Who needs attention?", "line": line,
        "students": {"count": n, "simulated": sim, "tag": "Simulated" if sim == n else "Mixed"},
        "groups": [{"kind": k, "label": LABELS[k][0], "tip": LABELS[k][1], "count": counts[k], "of": n,
                    "tag": "Simulated" if k == "wrongly_proven" else "Mixed" if sim != n else "Simulated",
                    "available": hidden or k != "wrongly_proven",
                    "note": NEEDS_HIDDEN if k == "wrongly_proven" and not hidden else None}
                   for k in SEVERITY],
        "rows": rows,
        "not_this": {**fb, "of_students": n, "rows": fb_rows[:20]},
        "flags": {"held": len(held), "open": [f for f in fl_all if f["status"] != "cleared"][:20], "of_students": n},
        "empty": None if rows else "Nobody is flagged. Students show up here when they have no plan, get stuck, "
                                   "have a plan change with no reason, are marked proven wrongly, or go away.",
    }


# ---------------------------------------------------------------- V2: what happened to this student?

STEP_QUESTIONS = {
    "consent": "Are you 18 or over, and is it fine to keep your answers?",
    "who": "What should we call you?",
    "background": "Which programme and semester are you in, and which earlier core courses did you not pass?",
    "goals": "What do you want to become?",
    "sharpen": "Funda can't plan that goal yet. Which of these should we plan?",
    "claims": "Which of these subjects do you already know, and how well?",
    "time": "How many hours a week, how long a sitting, and how do you like to learn?",
    "voice": "How should Funda talk to you?",
}


def _picked(step: str, val) -> str:
    """The student's pick in words. Typed text is shown as data, never run."""
    if not isinstance(val, dict):
        return str(val)[:160]
    if step == "goals":
        return ", ".join(x for x in [goal_name(val["lead"]) if val.get("lead") not in (None, "not_sure") else "Not sure yet"]
                         + [goal_name(g) for g in val.get("others", [])] if x)
    if step == "sharpen":
        return goal_name(val.get("plan_goal") or val.get("choice")) if (val.get("plan_goal") or val.get("choice")) else ""
    if step == "claims":
        return ", ".join(f"{c}: {lv.replace('_', ' ')}" for c, lv in (val.get("levels") or {}).items()) or "none"
    if step == "background":
        return (f"{str(val.get('programme', '')).upper()}, semester {val.get('semester')}; "
                f"{len(val.get('not_passed') or [])} earlier core course(s) not passed")
    if step == "time":
        return (f"{val.get('hours_per_week')} h/week, {val.get('session_minutes')} min a sitting, "
                f"learn by {', '.join(val.get('learn_by') or []) or 'no preference'}")
    if step == "consent":
        return "Yes" if val.get("adult") and val.get("store_answers") else "No"
    return ", ".join(f"{k}: {v}" for k, v in val.items())[:160]


def _onboarding(sid: str) -> dict | None:
    """The questions as the student met them: in order, what was offered, what she picked, and when.
    None for a seed student (no onboarding record). Rows saved before C1 say the options weren't recorded."""
    with db.cursor() as cur:
        cur.execute("SELECT id, facts, check_state, created_at, finished_at FROM p1_onboarding WHERE student_id=%s", (sid,))
        r = cur.fetchone()
    if r is None:
        return None
    facts = r["facts"] or {}
    steps = []
    for k in ("consent", "who", "background", "goals", "sharpen", "claims", "time", "voice"):
        v = facts.get(k)
        if v is None:
            continue
        val = v.get("value") if isinstance(v, dict) and "value" in v else v
        rec = isinstance(v, dict) and "offered" in v
        offered = v.get("offered") if isinstance(v, dict) else None
        typed = k == "who"
        steps.append({"step": k, "label": k.replace("_", " ").capitalize(), "question": STEP_QUESTIONS.get(k, k),
                      # a display name is for the student's own screens, not the journey list
                      "value": "(a name, kept private)" if typed else _picked(k, val),
                      "source": v.get("source") if isinstance(v, dict) else None,
                      "offered": offered, "options_recorded": rec, "typed": typed,
                      "at": v.get("at") if isinstance(v, dict) else None})
    cs = r["check_state"] or {}
    asked = []
    for a in cs.get("asked", []):
        asked.append({"item": a.get("item_id"), "subject": a.get("subject"), "topic": topic_name(a.get("micro")) if a.get("micro") else None,
                      "question": a.get("text"), "options": a.get("options"), "options_recorded": "options" in a,
                      "picked": a.get("response"), "dont_know": bool(a.get("dont_know")), "correct": bool(a.get("correct")),
                      "seconds": a.get("seconds") if "seconds" in a else round((a.get("minutes") or 0) * 60, 1), "at": a.get("at")})
    return {"draft": r["id"], "steps": steps, "check": asked, "skipped": bool(cs.get("skipped")),
            "started": r["created_at"].isoformat(timespec="seconds") if r["created_at"] else None,
            "finished": r["finished_at"].isoformat(timespec="seconds") if r["finished_at"] else None}


@router.get("/journey/{sid}")
def journey(sid: str) -> dict:
    """V2. Onboarding, each answer, each plan change with its sentence and her tap, and the flags."""
    w = _known(sid)
    tagged = _tagged_sessions()
    ob = _onboarding(sid)
    draft = ob["draft"] if ob else None
    beh = [e for e in behaviour.events(draft)] if draft else []
    beh += behaviour.events(sid)
    pending: dict[str, list[dict]] = {}
    for e in beh:
        if e["kind"] == "answer_given":
            pending.setdefault(e["data"].get("item"), []).append(e["data"])
    timeline: list[dict] = []
    answers = w.store.events(sid)
    for e in answers:
        d = (pending.get(e.item_id) or [None]).pop(0) if pending.get(e.item_id) else None
        timeline.append({"kind": "answer", "key": e.event_id, "day": round(e.timestamp_days, 2),
                         "topic": topic_name(e.node_id), "correct": e.raw_score >= 50,
                         "seconds": d.get("seconds") if d else None, "hints": d.get("hints") if d else None,
                         "dont_know": bool(d and d.get("dont_know")), "logged": d is not None})
    trig = dict(w.store.db.execute("SELECT version, trigger_event_id FROM plan_versions WHERE student_id=?", (sid,)).fetchall())
    cards = {c["version"]: c for c in views.change_cards(w, sid, 200)}
    changes = []
    for v in sorted(cards):
        c = cards[v]
        row = {"kind": "change", "key": f"v{v}", "version": v, "why": c["why"], "trigger": c["trigger"],
               "initial": c["initial"], "text": c["text"], "feedback": c["feedback"],
               "added": [x["name"] for x in c["named"]["added"]], "removed": [x["name"] for x in c["named"]["removed"]],
               "inserted": [x["name"] for x in c["named"]["inserted"]], "pruned": [x["name"] for x in c["named"]["pruned"]]}
        changes.append((trig.get(v), v, row))
    out: list[dict] = []
    for e in timeline:
        out.append(e)
        for ev, v, row in changes:
            if ev == e["key"]:
                out.append(row)
    placed = {r["key"] for r in out if r["kind"] == "change"}
    first = [r for _, v, r in changes if v == 1]
    rest = [r for _, v, r in changes if r["key"] not in placed and v != 1]
    out = first + out + rest
    held = flags.held_questions(sid)
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT ON (question_id) question_id, kind, generated, reason, note, created_at "
                    "FROM p1_flag_events WHERE student_id=%s ORDER BY question_id, id DESC", (sid,))
        fl = [{"question": r["question_id"], "status": "cleared" if r["kind"] == "clear" else ("held" if r["generated"] else "review_only"),
               "reason": r["reason"], "note": r["note"]} for r in cur.fetchall()]
    p = w.profile(sid)
    n_ans = len(answers)
    ch = [r for r in out if r["kind"] == "change" and not r["initial"]]
    line = (f"{n_ans} answer{'s' if n_ans != 1 else ''}, {len(ch)} plan change{'s' if len(ch) != 1 else ''}, "
            f"{len(held)} question{'s' if len(held) != 1 else ''} held out. Now on day {w.clock(sid):.0f}.")
    return {
        "title": "What happened to this student, and why?", "line": line, "student": sid,
        "label": label_of(w, sid), "tag": tag_for(w, sid, tagged), "synthetic": w.is_seed(sid),
        "goal": goal_name(p.goal_id), "day": w.clock(sid), "version": w.latest(sid)[0],
        "onboarding": ob["steps"] if ob else [
            {"label": "Source", "value": "Seed profile" if w.is_seed(sid) else "No onboarding record"},
            {"label": "Programme and year", "value": f"{p.programme.upper()} year {p.year}"},
            {"label": "Goal", "value": goal_name(p.goal_id)},
            {"label": "Hours a week", "value": f"{p.weekly_hours_available:g}"},
            {"label": "Skills claimed", "value": str(len(p.self_declared_skills))},
        ],
        "onboarding_check": ob["check"] if ob else [],
        "onboarding_meta": {"started": ob["started"], "finished": ob["finished"], "skipped": ob["skipped"]} if ob else None,
        "students": {"count": 1}, "timeline": out, "flags": fl, "behaviour": behaviour.replay(sid) | {"items": None},
        "counts": {"answers": n_ans, "changes": len(ch), "of_students": 1},
        "empty": None if out else "Nothing has happened yet. Answers and plan changes show up here as they come in.",
    }


class FastForward(BaseModel):
    days: int = Field(7, ge=1, le=7)


@router.post("/journey/{sid}/fast-forward")
def fast_forward(sid: str, body: FastForward | None = None) -> dict:
    """V2's one button: run a week on a COPY of the student (a mixed student, 60% right). The original is untouched."""
    w = _known(sid)
    before = w.latest(sid)[0]
    cid = _copy(w, sid, "ff")
    try:
        out = w.simulate_week(cid, "mixed")
        v0 = out["version_from"]
        card = views.change_card(w, cid, out["version_to"]) if out["version_to"] != v0 else None
        res = {"student": sid, "tag": tag_for(w, sid, _tagged_sessions()), "answered": out["answered"],
               "version_from": v0, "version_to": out["version_to"], "days": 7,
               "why": [reasons.sentence(t) for t in out["triggers"]] or [reasons.sentence("NO_EVIDENCE")],
               "change": reasons.scrub(card) if card else None, "week": _week(w, cid),
               "line": (f"On a copy, {out['answered']} answers over 7 days moved the plan from version {v0} to {out['version_to']}."
                        if out["version_to"] != v0 else
                        f"On a copy, {out['answered']} answers over 7 days left the plan as it was."),
               "original_version": before, "copy_deleted": True}
    finally:
        _drop(w, cid)
    return res


# ---------------------------------------------------------------- V3: does the plan react the right way?

def _pick_default(w: World) -> str:
    for sid in w.student_ids:
        latest = w.store.latest_plan(sid)
        if latest and latest[1].get("week", {}).get("blocks"):
            return sid
    return w.student_ids[0]


def _twin(w: World, sid: str, quality: str) -> dict:
    cid = _copy(w, sid, quality[0])
    try:
        v0 = w.latest(cid)[0]
        week0 = _week(w, cid)
        out = w.simulate_week(cid, quality)
        v1 = out["version_to"]
        card = views.change_card(w, cid, v1) if v1 != v0 else None
        return {"quality": quality, "answered": out["answered"], "version_from": v0, "version_to": v1,
                "right_share": {"strong": 0.9, "weak": 0.25}[quality], "week": _week(w, cid), "week_before": week0,
                "change": reasons.scrub(card) if card else None,
                "why": [reasons.sentence(t) for t in out["triggers"]]}
    finally:
        _drop(w, cid)


def _diff(a: list[dict], b: list[dict]) -> dict:
    ta, tb = {x["topic"] for x in a}, {x["topic"] for x in b}
    return {"only_strong": sorted(ta - tb), "only_weak": sorted(tb - ta), "same": sorted(ta & tb)}


@router.post("/twins")
def twins(student: str | None = None) -> dict:
    """V3. The same student twice: a strong quiz week against a weak one. Both are copies."""
    w = _w()
    sid = student or _pick_default(w)
    w = _known(sid)
    with w.lock:
        s, k = _twin(w, sid, "strong"), _twin(w, sid, "weak")
    d = _diff(s["week"], k["week"])
    names = {x["topic"]: x["name"] for x in s["week"] + k["week"]}
    d = {k2: [{"topic": t, "name": names[t]} for t in v] if k2 != "same" else v for k2, v in d.items()}
    different = bool(d["only_strong"] or d["only_weak"]) or [x["topic"] for x in s["week"]] != [x["topic"] for x in k["week"]]
    return {
        "title": "Does the plan react the right way?", "student": sid, "label": label_of(w, sid),
        "tag": tag_for(w, sid, _tagged_sessions()), "students": {"count": 1, "copies": 2},
        "strong": s, "weak": k, "diff": d, "different": different,
        "line": (f"One student, two copies. The strong copy got 90% right, the weak copy 25%. "
                 + (f"The plans differ: {len(d['only_strong'])} topic{'s' if len(d['only_strong']) != 1 else ''} only in the strong plan, "
                    f"{len(d['only_weak'])} only in the weak plan." if different else "The plans came out the same, which is a bug to look at.")),
    }


@router.get("/students")
def student_list() -> dict:
    w = _w()
    tagged = _tagged_sessions()
    return {"default": _pick_default(w),
            "students": [{"id": s, "label": label_of(w, s), "tag": tag_for(w, s, tagged)} for s in w.student_ids]}


@router.get("/students/{sid}/onboarding")
def student_onboarding(sid: str) -> dict:
    """Dev tools: what onboarding saved for this student (answers, reveal) and the profile the engine plans from."""
    w = _w()
    with db.cursor() as cur:
        cur.execute("SELECT id, facts, reveal, created_at, finished_at FROM p1_onboarding WHERE student_id=%s "
                    "ORDER BY finished_at DESC NULLS LAST LIMIT 1", (sid,))
        row = cur.fetchone()
    try:
        prof = w.profile(sid)
        profile = prof.model_dump(mode="json") if hasattr(prof, "model_dump") else dict(prof)
    except Exception:
        profile = None
    if row is None and profile is None:
        raise HTTPException(404, f"no student {sid!r}")
    return {"student_id": sid, "seed": w.is_seed(sid), "draft_id": row["id"] if row else None,
            "facts": row["facts"] if row else None, "reveal": row["reveal"] if row else None,
            "finished_at": row["finished_at"].isoformat() if row and row["finished_at"] else None,
            "profile": profile}


@router.delete("/students/{sid}")
def student_delete(sid: str) -> dict:
    """Dev tools: delete an onboarded student and everything saved for them. Seed students are refused (409)."""
    w = _w()
    try:
        removed = w.remove_student(sid)
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
    if not removed:
        raise HTTPException(404, f"no student {sid!r}")
    return {"ok": True, "student_id": sid, "removed": removed}


class DevNudge(BaseModel):
    text: str = Field(min_length=1, max_length=300)


class DevProposal(BaseModel):
    kind: str = Field(pattern="^(set_hours|reject_course|choose_option)$")
    payload: dict = Field(default_factory=dict)


def _dev_sid(w: World, sid: str) -> str:
    if sid not in w.student_ids:
        raise HTTPException(404, f"no student {sid!r}")
    return sid


@router.post("/students/{sid}/dev/nudge")
def dev_nudge(sid: str, body: DevNudge) -> dict:
    """Dev tools: put a nudge in Today's Waiting on you. The usual per-session limits apply (409 when they refuse)."""
    from prototype.api import nudges

    out = nudges._raise(_dev_sid(_w(), sid), "dev", {"dev": True}, body.text)
    if out is None:
        raise HTTPException(409, "the nudge limit for this session refused it; clear Waiting on you first")
    return out


@router.post("/students/{sid}/dev/proposal")
def dev_proposal(sid: str, body: DevProposal) -> dict:
    """Dev tools: a proposal as Plux would make it, so it waits for the student on Today."""
    from prototype.api import proposals

    w = _w()
    return proposals.create(w, _dev_sid(w, sid), body.kind, body.payload, origin="professor",
                            reason="Dev tools: a test proposal")


class DevArenaRun(BaseModel):
    axes: dict[str, int] = Field(min_length=1, max_length=12)


@router.post("/students/{sid}/dev/arena-run")
def dev_arena_run(sid: str, body: DevArenaRun) -> dict:
    """Dev tools: a counted run that sets Arena levels per axis (0..4), so the tape and record can be checked."""
    from prototype.api import arena

    _dev_sid(_w(), sid)
    if any(not 0 <= v <= 4 for v in body.axes.values()):
        raise HTTPException(422, "a level is 0 to 4")
    rid = arena.record_run(sid, room="dev", kind="practice", state="counted", title="Dev tools",
                           headline="Levels set from dev tools",
                           axes={k: {"level": v, "note": "set from dev tools"} for k, v in body.axes.items()})
    return {"run_id": rid}


@router.delete("/students/{sid}/dev/arena-runs")
def dev_arena_clear(sid: str) -> dict:
    """Dev tools: remove only the runs dev tools made."""
    _dev_sid(_w(), sid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_arena_runs WHERE student_id=%s AND room='dev'", (sid,))
        return {"removed": cur.rowcount}


@router.post("/students/{sid}/dev/clear-today")
def dev_clear_today(sid: str) -> dict:
    """Dev tools: empty Waiting on you. Rows are marked, not deleted, so the logs stay whole."""
    _dev_sid(_w(), sid)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_nudges SET status='dismissed' WHERE student_id=%s AND status IN ('ready','shown')", (sid,))
        n = cur.rowcount
        cur.execute("UPDATE p1_proposals SET status='stale', decided_at=now() WHERE student_id=%s AND status='proposed'",
                    (sid,))
        return {"nudges": n, "proposals": cur.rowcount}


# ---------------------------------------------------------------- V6: better or worse?

RUNS = OUT / "admin_runs"
TOLERANCE = 0.005
_job: dict = {"state": "idle"}
_job_lock = threading.Lock()


def _checks_from(quick: dict, coverage: dict | None) -> list[dict]:
    rows = [{"check": "Students are valid", "status": quick.get("students"), "value": None},
            {"check": "Events file is valid", "status": "PASS" if quick.get("events") == "PASS" else "FAIL", "value": None}]
    for name, s in (quick.get("suites") or {}).items():
        rows.append({"check": f"{name.replace('_', ' ').capitalize()} suite", "status": s.get("status"), "value": None,
                     "note": s.get("summary")})
    for g, kinds in (coverage or {}).items():
        if g.startswith("_"):
            continue
        shares = [v["share"] for v in kinds.values() if v.get("total") and v.get("share") is not None]
        if shares:
            rows.append({"check": f"Questions with a recorded source ({g})", "status": None, "value": round(min(shares), 4),
                         "count": sum(v["total"] for v in kinds.values())})
    return rows


def _read(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _archive() -> list[dict]:
    if not RUNS.exists():
        return []
    runs = [r for r in (_read(f) for f in sorted(RUNS.glob("*.json"))) if r]
    return runs


def _green(r: dict) -> bool:
    return all(c["status"] in (None, "PASS", "SKIP", "NOT_BUILT") for c in r["checks"])


def _compare(now: list[dict], last: dict | None) -> list[dict]:
    prev = {c["check"]: c for c in (last["checks"] if last else [])}
    rank = {"PASS": 2, "SKIP": 1, "NOT_BUILT": 1, "FAIL": 0}
    out = []
    for c in now:
        p = prev.get(c["check"])
        move = "new" if not p else "same"
        if p and c["value"] is not None and p["value"] is not None:
            d = c["value"] - p["value"]
            move = "same" if abs(d) <= TOLERANCE else ("up" if d > 0 else "down")
        elif p and c["status"] in rank and p["status"] in rank and c["status"] != p["status"]:
            move = "up" if rank[c["status"]] > rank[p["status"]] else "down"
        out.append({**c, "last": None if not p else (p["value"] if p["value"] is not None else p["status"]), "move": move,
                    "past_tolerance": move in ("up", "down") and (c["value"] is None or abs(c["value"] - p["value"]) > TOLERANCE)})
    return out


@router.get("/checks")
def checks() -> dict:
    """V6. This run against the last green run, each check up, down or the same, and whether it is past its tolerance."""
    runs = _archive()
    this = runs[-1] if runs else None
    if this is None:  # nothing run from the console yet: show the harness's own last quick result, if there is one
        q = _read(OUT / "quick.json")
        if q:
            this = {"at": q.get("date"), "checks": _checks_from(q, _read(OUT / "source_coverage.json")), "from": "quick.json"}
    prior = [r for r in runs[:-1] if _green(r)]
    last_green = prior[-1] if prior else None
    rows = _compare(this["checks"], last_green) if this else []
    down = [r for r in rows if r["move"] == "down"]
    n = len(rows)
    if this is None:
        line = "No run yet."
        empty = ("Press Run all. It runs the quick checks here with no model and no outbound call, which takes about a minute."
                 if EVALS_MAIN.exists() else UNAVAILABLE)
    else:
        empty = None
        line = (f"{n} checks. {len(down)} got worse, {sum(1 for r in rows if r['move'] == 'up')} got better, "
                f"{sum(1 for r in rows if r['move'] in ('same', 'new'))} stayed or are new"
                + (f", compared with the last green run on {last_green['at'][:10]}." if last_green else ", and there is no earlier green run to compare with."))
    return {"title": "Did the last change make things better or worse?", "line": line, "tag": "Simulated",
            "students": {"count": len(_w().seed_ids), "tag": "Simulated"},
            "at": this["at"] if this else None, "last_green_at": last_green["at"] if last_green else None,
            "tolerance": TOLERANCE, "rows": rows, "job": _job, "empty": empty,
            "can_run": EVALS_MAIN.exists(), "note": None if EVALS_MAIN.exists() else UNAVAILABLE}


UNAVAILABLE = ("The checks harness (evals/) isn't in this install, so Run all can't run here. "
               "Run `python -m evals --quick` from the repo and the result shows up on this view.")


def _run_quick() -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LANGFUSE_", "OPENAI_", "ANTHROPIC_")) and k != "LLM_API_KEY"}
    env.update({"LLM_FAKE": "1", "FUNDA_TRACING": "off", "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        r = subprocess.run([sys.executable, "-m", "evals", "--quick"], cwd=ROOT, env=env, capture_output=True,
                           text=True, timeout=600)
        q = _read(OUT / "quick.json") or {}
        rows = _checks_from(q, _read(OUT / "source_coverage.json"))
        RUNS.mkdir(parents=True, exist_ok=True)
        at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (RUNS / f"{at.replace(':', '')}.json").write_text(json.dumps({"at": at, "checks": rows, "exit": r.returncode}), encoding="utf-8")
        _job.update({"state": "done", "exit": r.returncode})
    except Exception as e:  # noqa: BLE001
        _job.update({"state": "error", "error": f"{type(e).__name__}: {str(e)[:160]}"})


@router.post("/checks/run")
def checks_run() -> dict:
    """V6's one button. Runs the quick suite on a thread and returns at once; GET /checks shows `job` while it runs."""
    with _job_lock:
        if not EVALS_MAIN.exists():
            _job.clear()
            _job.update({"state": "unavailable", "error": UNAVAILABLE})
            return dict(_job)
        if _job.get("state") == "running":
            return _job
        _job.clear()
        _job.update({"state": "running", "started": time.time()})
        threading.Thread(target=_run_quick, daemon=True).start()
    return _job


# ---------------------------------------------------------------- V7: the lead's situations

NEEDS_SIM = "Needs the simulator"
PRESETS = [
    ("strong_honest", "Strong and honest", "Never assigned content already proven (PS 2.3)", "0 proven topics planned again after a strong week", True),
    ("overclaimer", "Claims high, answers low", "Claims alone never prove a topic", "0 proven topics for a student with claims and no answers", True),
    ("admin_edit", "Admin edit mid-run", "A score edit re-plans, and the plan says why", "A new plan version that names the admin edit", True),
    ("low_cgpa", "Low CGPA", "Backlogs first, credit load within the cap", "0 plans over the cap; backlog planned within 4 weeks", False),
    ("not_studying", "Not studying", "Nothing piles up while away; a short restart session", "No guilt wording; restart 15 min or less", True),
    ("slow", "Studies slowly", "Fluency practice appears; week sized to real pace", "Planned minutes within available minutes", True),
    ("revision", "Needs revision", "Review cards on the ladder dates", "8 reviews a week or fewer", True),
    ("repeats", "Same question 50 times", "The picker doesn't re-serve it; no mastery inflation", "Gain from repeats 2 to 50 is 0.05 or less", True),
    ("hints_guesses", "Hint and guess habits", "Guided mode; fast wrong answers count less", "Weights as specified", True),
    ("exam_soon", "Exam in 10 days", "A sprint week is offered", "Sprint within 1 day of the event", False),
]


def _topics_proven(w: World, sid: str) -> set[str]:
    return {t for t, s in w.store.states(sid).items() if s.proficiency_demonstrated}


def _run_preset(w: World, key: str, sid: str) -> dict:
    """Returns {seen, passed}. Runs on a copy; nothing persists."""
    if key == "strong_honest":
        cid = _copy(w, sid, "sh")
        try:
            w.simulate_week(cid, "strong")
            proven = _topics_proven(w, cid)
            _, plan = w.latest(cid)
            again = [b["micro"] for b in plan["week"]["blocks"] if b["micro"] in proven and not b["reason"].startswith("REVIEW")]
            return {"seen": f"{len(again)} proven topics planned again (of {len(proven)} proven)", "passed": not again}
        finally:
            _drop(w, cid)
    if key == "overclaimer":
        p = w.profile(sid)
        proven = [t for t, s in w.store.states(sid).items() if s.proficiency_demonstrated]
        none = not w.store.events(sid)
        return {"seen": f"{len(p.self_declared_skills)} claims, {len(proven)} proven topics"
                        + ("" if none else f", {len(w.store.events(sid))} answers on record"),
                "passed": (not proven) if none else None}
    if key == "admin_edit":
        cid = _copy(w, sid, "ae")
        try:
            w.simulate_week(cid, "mixed")
            evs = w.store.events(cid)
            if not evs:
                return {"seen": "no answers to edit", "passed": None}
            v0 = w.latest(cid)[0]
            w.admin_edit_score(cid, evs[0].event_id, 0.0 if evs[0].raw_score >= 50 else 100.0)
            v1 = w.latest(cid)[0]
            trig = [h for h in w.store.plan_history(cid) if h["version"] == v1][0]["trigger"] if v1 > v0 else None
            return {"seen": f"plan version {v0} to {v1}; reason: {reasons.sentence(trig) if trig else 'no new version'}",
                    "passed": bool(trig == "T7_ADMIN_EDIT")}
        finally:
            _drop(w, cid)
    from prototype.api import timemachine  # noqa: PLC0415  (D1: the simulator runs these on copies)

    try:
        return timemachine.run_preset(key, sid)
    except KeyError:
        return {"seen": NEEDS_SIM, "passed": None}


def _preset_row(p: tuple, result: dict | None = None, sid: str | None = None) -> dict:
    key, name, expect, grader, runnable = p
    row = {"id": key, "name": name, "expected": expect, "grader": grader, "runnable": runnable,
           "seen": None, "result": "not_run" if runnable else "needs_simulator"}
    if result:
        row["seen"] = result["seen"]
        row["result"] = "pass" if result["passed"] else ("fail" if result["passed"] is False else "not_checked")
        row["student"] = sid
    return row


@router.get("/situations")
def situations() -> dict:
    """V7. The lead's presets as rows. Most run on a throwaway copy (the D1 simulator); any left say what they need."""
    n_run = sum(1 for p in PRESETS if p[4])
    return {"title": "Do the lead's situations behave?", "tag": "Simulated",
            "line": f"{len(PRESETS)} situations. {n_run} can run today on one simulated student each; "
                    f"{len(PRESETS) - n_run} need the behaviour simulator first (Part 4 P0 to P4).",
            "students": {"count": 1, "tag": "Simulated"}, "rows": [_preset_row(p) for p in PRESETS]}


@router.post("/situations/{key}/run")
def situation_run(key: str, student: str | None = None) -> dict:
    p = next((x for x in PRESETS if x[0] == key), None)
    if p is None:
        raise HTTPException(404, "unknown situation")
    if not p[4]:
        return _preset_row(p)
    w = _w()
    sid = student or _pick_default(w)
    _known(sid)
    with w.lock:
        res = _run_preset(w, key, sid)
    return _preset_row(p, res, sid) | {"tag": tag_for(w, sid, _tagged_sessions()), "count": 1}


# ---------------------------------------------------------------- V4: where do new students get stuck in onboarding?

ONBOARDING_STEPS = ["consent", "who", "background", "goals", "sharpen", "claims", "check", "time", "voice", "finish"]
STEP_LABELS = {"consent": "Agree", "who": "Name", "background": "Background", "goals": "Goals", "sharpen": "Sharpen goal",
               "claims": "Claims", "check": "Quick check", "time": "Time", "voice": "Voice", "finish": "Finished"}


def _draft_times(d: dict) -> dict[str, float]:
    """Seconds spent on each step: the gap between its answer and the one before. A step with no recorded time is left
    out (drafts saved before C1 keep no times). The quick check's time is the sum of its answer times."""
    from datetime import datetime

    def t(x):
        try:
            return datetime.fromisoformat(x).timestamp()
        except (TypeError, ValueError):
            return None

    facts, cs = d["facts"] or {}, d["check_state"] or {}
    prev = d["created_at"].timestamp() if d["created_at"] else None
    out: dict[str, float] = {}
    for s in ONBOARDING_STEPS:
        if s == "check":
            secs = [a.get("seconds") for a in cs.get("asked", []) if a.get("seconds") is not None]
            if secs:
                out[s] = float(sum(secs))
            continue
        v = facts.get(s)
        at = t(v.get("at")) if isinstance(v, dict) else None
        if at is not None and prev is not None:
            out[s] = max(0.0, at - prev)
        if at is not None:
            prev = at
    return out


def kg_names() -> dict[str, str]:
    from prototype.api import kg_read

    return {c: (v.get("name") or c) for c, v in kg_read.course_names().items()}


@router.get("/onboarding")
def onboarding_funnel() -> dict:
    """V4. The steps as a funnel: how many reached each, time per step, and what students said against what the quick check found."""
    import statistics

    w = _w()
    with db.cursor() as cur:
        cur.execute("SELECT id, student_id, facts, check_state, created_at, finished_at FROM p1_onboarding ORDER BY created_at")
        drafts = [dict(r) for r in cur.fetchall()]
    tagged = _tagged_sessions()
    started = len(drafts)
    reached = {s: 0 for s in ONBOARDING_STEPS}
    times: dict[str, list[float]] = {s: [] for s in ONBOARDING_STEPS}
    times_s: dict[str, list[float]] = {s: [] for s in ONBOARDING_STEPS}  # teammate-tagged sessions only
    for d in drafts:
        facts, cs = d["facts"] or {}, d["check_state"] or {}
        for s in ONBOARDING_STEPS:
            if s == "check":
                ok = bool(cs.get("asked")) or bool(cs.get("done"))
            elif s == "finish":
                ok = bool(d["finished_at"])
            else:
                ok = s in facts or (s == "sharpen" and "claims" in facts)  # sharpen is skipped for a mapped goal
            reached[s] += ok
        for s, secs in _draft_times(d).items():
            times[s].append(secs)
            if d["student_id"] in tagged:
                times_s[s].append(secs)

    def med(xs):
        return round(statistics.median(xs), 1) if xs else None

    funnel = []
    for i, s in enumerate(ONBOARDING_STEPS):
        nxt = reached[ONBOARDING_STEPS[i + 1]] if i + 1 < len(ONBOARDING_STEPS) else None
        funnel.append({"step": s, "label": STEP_LABELS[s], "reached": reached[s], "of": started,
                       "share": round(reached[s] / started, 3) if started else None,
                       "left_here": max(0, reached[s] - nxt) if nxt is not None else 0,
                       "median_seconds": med(times[s]), "seconds_count": len(times[s]),
                       "session_median_seconds": med(times_s[s]), "session_count": len(times_s[s]),
                       "tag": "Onboarded"})
    timed = [f for f in funnel if f["median_seconds"] is not None]
    slowest = max(timed, key=lambda f: f["median_seconds"]) if timed else None
    leak = max((f for f in funnel if f["step"] != "finish"), key=lambda f: f["left_here"], default=None)
    # said against tested, by subject: what students claimed, and what the quick check then found
    said: dict[str, dict] = {}
    for d in drafts:
        for code in (((d["facts"] or {}).get("claims") or {}).get("value") or {}).get("levels", {}):
            said.setdefault(code, {"said": 0, "asked": 0, "right": 0, "dont_know": 0})["said"] += 1
        for a in (d["check_state"] or {}).get("asked", []):
            row = said.setdefault(a.get("subject"), {"said": 0, "asked": 0, "right": 0, "dont_know": 0})
            row["asked"] += 1
            row["right"] += bool(a.get("correct"))
            row["dont_know"] += bool(a.get("dont_know"))
    names = kg_names()
    said_rows = [{"area": c, "name": names.get(c, c), **v, "right_share": round(v["right"] / v["asked"], 3) if v["asked"] else None}
                 for c, v in sorted(said.items(), key=lambda kv: (-kv[1]["asked"], str(kv[0]))) if c]
    if started:
        line = (f"{started} student{'s' if started != 1 else ''} started onboarding and {reached['finish']} finished. "
                + (f"Most leave at \"{leak['label']}\" ({leak['left_here']}). " if leak and leak["left_here"] else "")
                + (f"The slowest step is \"{slowest['label']}\" at {slowest['median_seconds']:.0f} seconds (median of {slowest['seconds_count']})."
                   if slowest else "No step times yet: they are recorded from now on."))
    else:
        line = "Nobody has started onboarding yet."
    return {"title": "Where do new students get stuck in onboarding?", "line": line, "tag": "Onboarded",
            "students": {"count": started, "finished": reached["finish"], "tag": "Onboarded"},
            "funnel": funnel, "slowest": slowest, "said_vs_tested": said_rows,
            "questions": {"asked": sum(r["asked"] for r in said_rows), "of_students": started},
            "empty": None if started else "Onboarding runs from the student's first screen. Once someone starts, each step shows here."}


# ---------------------------------------------------------------- V5: which goals and topics can we really serve?

def _question_counts(w: World) -> dict[str, set[str]]:
    """topic -> the distinct questions that can reach a student for it (retired ones are already out of the catalogue)."""
    from prototype.api import kg_read

    per: dict[str, set[str]] = {}
    for r in w.kg.resources.values():
        if r.activity in ("quiz_item", "active_exercise"):
            per.setdefault(r.micro, set()).add(kg_read.question_id(r.id))
    return per


_COVERAGE: dict = {}  # key -> (made_at, result); a dashboard read, so up to 60 s old is fine. reset.run() clears it
_COVERAGE_TTL_S = 60.0


def _coverage(w: World) -> dict:
    """The coverage rows and gaps, cached for 60 s per (students, catalogue size): /coverage and /coverage.csv both
    need it and it takes seconds to build."""
    key = (len(w.student_ids), len(w.kg.resources), len(w.kg.goals))
    hit = _COVERAGE.get(key)
    if hit and time.monotonic() - hit[0] < _COVERAGE_TTL_S:
        return hit[1]
    out = _coverage_build(w)
    _COVERAGE.clear()
    _COVERAGE[key] = (time.monotonic(), out)
    return out


def _coverage_build(w: World) -> dict:
    per = _question_counts(w)
    ids = w.student_ids
    by_goal: dict[str, list[str]] = {}
    for s in ids:
        by_goal.setdefault(w.profile(s).goal_id, []).append(s)
    rows, gaps = [], []
    for g in w.kg.goals.values():
        studs = by_goal.get(g.id, [])
        plans = sum(1 for s in studs if (w.store.latest_plan(s) or (0, {}))[1].get("week", {}).get("blocks"))
        buckets = {"0": 0, "1": 0, "2": 0, "3+": 0}
        for t in g.targets:
            n = len(per.get(t, ()))
            buckets["3+" if n >= 3 else str(n)] += 1
            if n < 3:
                gaps.append({"goal": g.id, "goal_name": g.name, "topic": t, "topic_name": topic_name(t), "questions": n,
                             "students_on_goal": len(studs)})
        rows.append({"programme": "CSE and Mechanical", "goal": g.id, "goal_name": g.name,
                     "has_map": goal_graphs.plan_scope(w.kg, g.id)["mapped"],  # one definition, as /api/goals
                     "students": len(studs), "plans_made": plans, "topics": len(g.targets), "topics_by_questions": buckets,
                     "tag": "Simulated" if all(w.is_seed(s) for s in studs) else "Mixed"})
    rows.sort(key=lambda r: (-r["students"], r["goal"]))
    gaps.sort(key=lambda g: (g["questions"], -g["students_on_goal"], g["goal"], g["topic"]))
    return {"rows": rows, "gaps": gaps, "n": len(ids)}


def _mechanical_software_readiness(w: World) -> dict:
    """Count active quick checks accessible through the Mechanical Software programme or goal."""
    from prototype.api.engine2.picker import TRUSTED

    outside = w.kg.ext_goal_targets.get("GOAL_SDE", {})
    resources = _question_counts(w)
    with db.cursor() as cur:
        cur.execute(
            """WITH priority AS (
                 SELECT dst AS skill FROM kg_edges
                 WHERE src = 'goal_software_engineer' AND type = 'needs' AND w >= 0.7::real
               ), eligible AS (
                 SELECT tests.dst AS skill, q.id, n.graph
                 FROM kg_edges tests JOIN kg_questions q ON q.id = tests.src
                 JOIN kg_nodes n ON n.id = q.id
                 WHERE tests.type = 'tests' AND q.kind = 'question' AND NOT q.needs_figure
                   AND q.format IN ('mcq', 'msq', 'numeric') AND q.trust = ANY(%s)
                   AND q.bank_version = (SELECT max(version) FROM bank_releases)
                   AND NOT EXISTS (SELECT 1 FROM p1_retired_questions r WHERE r.question_id = q.id)
               )
               SELECT p.skill, e.id, e.graph
               FROM priority p LEFT JOIN eligible e ON e.skill = p.skill
               ORDER BY p.skill, e.id""",
            (sorted(TRUSTED),),
        )
        questions = {}
        for row in cur.fetchall():
            skill, item_id, graph = row["skill"], row["id"], row["graph"]
            visible = graph == "cs" if skill in outside else item_id in resources.get(skill, ())
            ids = questions.setdefault(skill, set())
            if item_id and visible:
                ids.add(item_id)
    counts = [{"skill": skill, "name": topic_name(skill), "questions": len(ids),
               "path": "outside" if skill in outside else "practice"}
              for skill, ids in questions.items()]
    return {"programme": "Mechanical", "goal": "Software Engineering", "priority_units": len(counts),
            "ready_units": sum(row["questions"] >= 3 for row in counts), "skills": counts}


@router.get("/coverage")
def coverage_grid() -> dict:
    """V5. Programme by goal: students, plans made, and how many topics have 0, 1, 2 or 3 or more questions."""
    w = _w()
    c = _coverage(w)
    rows, n = c["rows"], c["n"]
    unmapped = sum(r["students"] for r in rows if not r["has_map"])
    topics = sum(r["topics"] for r in rows)
    thin = sum(r["topics_by_questions"][k] for r in rows for k in ("0", "1", "2"))
    zero = sum(r["topics_by_questions"]["0"] for r in rows)
    no_plan = sum(r["students"] - r["plans_made"] for r in rows)
    line = (f"{unmapped} of {n} students have a goal with no topic map. {zero} of {topics} goal topics have no questions "
            f"and {thin} have fewer than 3." + (f" {no_plan} students have no plan this week." if no_plan else ""))
    return {"title": "Which goals and topics can we really serve?", "line": line, "tag": cohort_tag(w),
            "students": {"count": n, "on_unmapped_goals": unmapped, "no_plan": no_plan},
            "topics": {"count": topics, "no_questions": zero, "fewer_than_3": thin},
            "rows": rows, "gaps": {"count": len(c["gaps"]), "rows": c["gaps"][:200]},
            "export": "/api/admin/coverage.csv",
            "mechanical_software": _mechanical_software_readiness(w),
            "empty": None if rows else "The catalogue has no goals."}


@router.get("/coverage.csv")
def coverage_csv():
    """V5's one button: the gap list as CSV (goal, topic, questions on file, students on the goal), for tech-1 to read."""
    import csv
    import io

    from fastapi.responses import Response

    c = _coverage(_w())
    buf = io.StringIO()
    wr = csv.writer(buf)
    wr.writerow(["goal_id", "goal", "topic_id", "topic", "questions", "students_on_goal"])
    for g in c["gaps"]:
        wr.writerow([g["goal"], g["goal_name"], g["topic"], g["topic_name"], g["questions"], g["students_on_goal"]])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="coverage_gaps.csv"'})


# ---------------------------------------------------------------- the live overview and feed

_feed_lock = threading.Lock()
FEED_FIRST = 100  # how much history the first look at a source keeps
FEED_KINDS = ("answer", "plan", "flag", "tap", "onboarding", "edit")


def _ev_rows(w: World) -> list[tuple]:
    """(event_id, student, day, topic, correct) for every graded answer, copies left out."""
    q = ("SELECT event_id, student_id, json_extract(payload_json,'$.timestamp_days'), json_extract(payload_json,'$.node_id'), "
         "json_extract(payload_json,'$.raw_score'), json_extract(payload_json,'$.item_id') FROM evidence_log ORDER BY event_id")
    return [r for r in w.store.db.execute(q).fetchall() if not is_copy(r[1])]


def _version_days(w: World, ev: list[tuple]) -> dict[tuple[str, int], float]:
    """(student, version) -> the day of the answer that caused it; with no answer behind it (an edit, a goal change), the
    day of the version before. Version 1 is day 0."""
    day_of = {r[0]: r[2] for r in ev}
    out: dict[tuple[str, int], float] = {}
    last: dict[str, float] = {}
    for sid, v, tev in w.store.db.execute("SELECT student_id, version, trigger_event_id FROM plan_versions ORDER BY student_id, version"):
        if is_copy(sid):
            continue
        d = day_of.get(tev) if tev is not None else None
        d = float(d) if d is not None else last.get(sid, 0.0)
        out[(sid, v)] = d
        last[sid] = d
    return out


_PROOFS: dict[tuple, list[float]] = {}


def _held_all() -> dict[str, frozenset]:
    """Every student's held (flagged, generated) question ids, in one query."""
    with db.cursor() as cur:
        cur.execute("SELECT student_id, question_id FROM (SELECT DISTINCT ON (student_id, question_id) student_id, question_id, "
                    "kind, generated FROM p1_flag_events ORDER BY student_id, question_id, id DESC) t WHERE kind='flag' AND generated")
        out: dict[str, set] = {}
        for r in cur.fetchall():
            out.setdefault(r["student_id"], set()).add(r["question_id"])
    return {k: frozenset(v) for k, v in out.items()}


def _proof_days(w: World, sid: str, n: int, last_id: int, held: frozenset) -> list[float]:
    """The day each topic of this student first turned Proven, by replaying her answers (held answers skipped).
    Kept per (student, answer count, newest answer, held set), so an idle poll replays nobody."""
    key = (sid, n, last_id, held)
    if key not in _PROOFS:
        from prototype.api import kg_read

        states = w.store.priors(w.profile(sid))
        days = []
        for e in w.store.events(sid):
            if held and kg_read.question_id(e.item_id or "") in held:
                continue
            was = states[e.node_id].proficiency_demonstrated
            states[e.node_id] = w.store._apply(states[e.node_id], e, w.store.calib)
            if states[e.node_id].proficiency_demonstrated and not was:
                days.append(float(e.timestamp_days))
        for k in [k for k in _PROOFS if k[0] == sid]:
            del _PROOFS[k]
        _PROOFS[key] = days
    return _PROOFS[key]


def _series(by_day: dict[int, float]) -> list[dict]:
    return [{"day": d, "value": round(v, 3) if isinstance(v, float) else v} for d, v in sorted(by_day.items())]


@router.get("/overview")
def overview() -> dict:
    """The live numbers for the whole cohort: active students, answers, proofs, plan changes, flags and "Not this" taps.
    Each has a total, a count of students, a tag and a daily series on the simulated day."""
    from collections import defaultdict

    from prototype.api import kg_read

    w = _w()
    ids = [s for s in w.student_ids if not is_copy(s)]
    idset = set(ids)
    sim = sum(1 for s in ids if w.is_seed(s))
    tag = "Simulated" if sim == len(ids) else "Mixed"
    ev = [r for r in _ev_rows(w) if r[1] in idset]
    answers, active = defaultdict(int), defaultdict(set)
    for _, sid, day, _, _, _ in ev:
        answers[int(day)] += 1
        active[int(day)].add(sid)
    vday = _version_days(w, ev)
    changes = defaultdict(int)
    for (sid, v), d in vday.items():
        if v > 1 and sid in idset:
            changes[int(d)] += 1
    proofs = defaultdict(int)
    proof_students = set()
    held = _held_all()
    n_of: dict[str, int] = defaultdict(int)
    last_of: dict[str, int] = defaultdict(int)
    for r in ev:
        n_of[r[1]] += 1
        last_of[r[1]] = max(last_of[r[1]], r[0])
    for sid in ids:
        if not n_of[sid]:
            continue
        for d in _proof_days(w, sid, n_of[sid], last_of[sid], held.get(sid, frozenset())):
            proofs[int(d)] += 1
            proof_students.add(sid)
    taps = defaultdict(int)
    tap_students = set()
    with db.cursor() as cur:
        cur.execute("SELECT student_id, version FROM p1_change_feedback WHERE verdict='not_this'")
        for r in cur.fetchall():
            if r["student_id"] in idset:
                taps[int(vday.get((r["student_id"], r["version"]), 0.0))] += 1
                tap_students.add(r["student_id"])
        cur.execute("SELECT DISTINCT ON (student_id, question_id) student_id, question_id, kind FROM p1_flag_events "
                    "ORDER BY student_id, question_id, id")
        raw_flags = [dict(r) for r in cur.fetchall()]
    fl, fl_students = defaultdict(int), set()
    ans_day = {(r[1], kg_read.question_id(r[5])): int(r[2]) for r in ev if r[5]}
    for f in raw_flags:
        if f["student_id"] in idset and f["kind"] == "flag":
            fl[ans_day.get((f["student_id"], f["question_id"]), int(w.clock(f["student_id"])))] += 1
            fl_students.add(f["student_id"])
    last_day = max([d for d in answers] + [0])
    recent = lambda m: sum(v for d, v in m.items() if d > last_day - 7)  # noqa: E731
    kpis = [
        {"key": "active", "label": "Students answering", "value": len({s for v in active.values() for s in v}),
         "recent": len({s for d, v in active.items() if d > last_day - 7 for s in v}), "students": len(ids), "tag": tag,
         "series": _series({d: len(v) for d, v in active.items()}),
         "tip": "Students with at least one graded answer. The series is how many answered on each day."},
        {"key": "answers", "label": "Answers", "value": len(ev), "recent": recent(answers), "students": len({r[1] for r in ev}),
         "tag": tag, "series": _series(answers), "tip": "Graded answers in the evidence log."},
        {"key": "proofs", "label": "Topics proven", "value": sum(proofs.values()), "recent": recent(proofs),
         "students": len(proof_students), "tag": tag, "series": _series(proofs),
         "tip": "Times a topic turned Proven, found by replaying each student's answers."},
        {"key": "plan_changes", "label": "Plan changes", "value": sum(changes.values()), "recent": recent(changes),
         "students": len({s for (s, v) in vday if v > 1 and s in idset}), "tag": tag, "series": _series(changes),
         "tip": "New plan versions after the first. The day is the day of the answer behind it, or of the change before."},
        {"key": "flags", "label": "Flagged questions", "value": sum(fl.values()), "recent": recent(fl),
         "students": len(fl_students), "tag": tag, "series": _series(fl), "tip": "Questions a student flagged (S6)."},
        {"key": "not_this", "label": "\"Not this\" taps", "value": sum(taps.values()), "recent": recent(taps),
         "students": len(tap_students), "tag": tag, "series": _series(taps),
         "tip": "Plan changes a student said weren't right (S5)."},
    ]
    return {"title": "What is happening right now?",
            "line": (f"{len(ids)} students, {len(ev)} answers so far; {kpis[3]['value']} plan changes, {kpis[2]['value']} topics proven, "
                     f"{kpis[4]['value']} flags and {kpis[5]['value']} \"Not this\" taps."),
            "tag": tag, "students": {"count": len(ids), "simulated": sim, "tag": tag}, "last_day": last_day,
            "kpis": kpis, "empty": None if ev else "No answers yet. The numbers fill in as students answer."}


def _plan_day(w: World, sid: str, v: int) -> float | None:
    """The day of the answer behind plan version v; with none, of the nearest earlier version that has one."""
    while v >= 1:
        row = w.store.db.execute("SELECT trigger_event_id FROM plan_versions WHERE student_id=? AND version=?", (sid, v)).fetchone()
        if row and row[0] is not None:
            e = w.store.db.execute("SELECT json_extract(payload_json,'$.timestamp_days') FROM evidence_log WHERE event_id=?", (row[0],)).fetchone()
            return float(e[0]) if e and e[0] is not None else None
        v -= 1
    return 0.0


def _feed_discover(w: World) -> None:
    """Notice what is new in each source and add it to p1_feed. Each source is asked only for what is past the mark
    kept for it, so an idle poll costs a handful of max() queries. A reset (a source's newest id falls below the
    mark, or p1_clock lost its marker row) starts the feed over."""
    from datetime import datetime

    from psycopg.types.json import Jsonb

    new: list[tuple] = []  # (kind, src_key, src_n, student, day, text, data)
    first = FEED_FIRST
    with db.cursor() as cur:
        # a reset empties p1_clock, so a missing marker row means the world was reset since the last look
        cur.execute("SELECT 1 FROM p1_clock WHERE student_id='~feed-epoch'")
        if cur.fetchone() is None:
            cur.execute("DELETE FROM p1_feed")
            cur.execute("INSERT INTO p1_clock (student_id, now_days) VALUES ('~feed-epoch', 0) ON CONFLICT DO NOTHING")
        cur.execute("SELECT kind, max(src_n) hw FROM p1_feed GROUP BY kind")
        hw = {r["kind"]: r["hw"] for r in cur.fetchall()}

        def mark(kind: str, now_max) -> int | None:
            """The mark for a kind, or None when it has none (first look, or a reset just cleared it)."""
            h = hw.get(kind)
            if h is not None and (now_max or 0) < h:
                cur.execute("DELETE FROM p1_feed WHERE kind=%s", (kind,))
                return None
            return h

        db_ = w.store.db
        # answers
        top = db_.execute("SELECT max(event_id) FROM evidence_log").fetchone()[0] or 0
        h = mark("answer", top)
        if h is None or top > h:
            q = ("SELECT event_id, student_id, json_extract(payload_json,'$.timestamp_days'), json_extract(payload_json,'$.node_id'), "
                 "json_extract(payload_json,'$.raw_score') FROM evidence_log WHERE event_id > ? ORDER BY event_id " + ("DESC LIMIT ?" if h is None else "LIMIT ?"))
            for eid, sid, day, topic, score in db_.execute(q, (h or 0, first if h is None else 500)).fetchall():
                if not is_copy(sid):
                    new.append(("answer", str(eid), eid, sid, float(day), f"{sid} answered {topic_name(topic)}: {'right' if score >= 50 else 'wrong'}",
                                {"topic": topic, "correct": score >= 50}))
        # plan changes (the first plan is not a change)
        top = db_.execute("SELECT max(rowid) FROM plan_versions").fetchone()[0] or 0
        h = mark("plan", top)
        if h is None or top > h:
            q = ("SELECT rowid, student_id, version, trigger FROM plan_versions WHERE rowid > ? AND version > 1 ORDER BY rowid "
                 + ("DESC LIMIT ?" if h is None else "LIMIT ?"))
            for rid, sid, v, trig in db_.execute(q, (h or 0, first if h is None else 500)).fetchall():
                if not is_copy(sid):
                    new.append(("plan", str(rid), rid, sid, _plan_day(w, sid, v), f"{sid}: plan version {v}. {reasons.sentence(trig)}",
                                {"version": v, "trigger": reasons.slug(trig)}))
        # flags
        cur.execute("SELECT max(id) m FROM p1_flag_events")
        h = mark("flag", cur.fetchone()["m"])
        cur.execute("SELECT id, student_id, question_id, kind, reason FROM p1_flag_events WHERE id > %s ORDER BY id DESC LIMIT %s",
                    (h or 0, first if h is None else 500))
        for r in reversed(cur.fetchall()):
            if not is_copy(r["student_id"]):
                t = (f"{r['student_id']} flagged a question ({r['reason']})" if r["kind"] == "flag"
                     else f"A flag on a question was cleared for {r['student_id']}")
                new.append(("flag", str(r["id"]), r["id"], r["student_id"], None, t, {"question": r["question_id"], "action": r["kind"]}))
        # "Not this" and "Yes" taps, keyed by when they were made
        cur.execute("SELECT (extract(epoch from max(updated_at)) * 1000000)::bigint m FROM p1_change_feedback")
        h = mark("tap", cur.fetchone()["m"])
        cur.execute("SELECT student_id, version, verdict, (extract(epoch from updated_at) * 1000000)::bigint us FROM p1_change_feedback "
                    "WHERE (extract(epoch from updated_at) * 1000000)::bigint > %s ORDER BY updated_at DESC LIMIT %s",
                    (h or 0, first if h is None else 500))
        for r in reversed(cur.fetchall()):
            if not is_copy(r["student_id"]):
                new.append(("tap", f"{r['student_id']}:{r['version']}:{r['us']}", r["us"], r["student_id"], None,
                            f"{r['student_id']} tapped \"{'Not this' if r['verdict'] == 'not_this' else 'Yes'}\" on plan version {r['version']}",
                            {"version": r["version"], "verdict": r["verdict"]}))
        # onboarding steps, by the time each was saved (the newest 200 drafts: older ones don't change)
        h = hw.get("onboarding")
        cur.execute("SELECT id, student_id, facts, finished_at FROM p1_onboarding ORDER BY created_at DESC LIMIT 200")
        for r in cur.fetchall():
            who = r["student_id"] or f"draft {r['id'][:6]}"
            for step, v in (r["facts"] or {}).items():
                at = v.get("at") if isinstance(v, dict) else None
                if at:
                    n = int(datetime.fromisoformat(at).timestamp())
                    if h is None or n >= h:
                        new.append(("onboarding", f"{r['id']}:{step}", n, r["student_id"], None,
                                    f"{who} answered the \"{STEP_LABELS.get(step, step)}\" step of onboarding", {"step": step}))
            if r["finished_at"]:
                n = int(r["finished_at"].timestamp())
                if h is None or n >= h:
                    new.append(("onboarding", f"{r['id']}:finish", n, r["student_id"], None, f"{who} finished onboarding", {"step": "finish"}))
        # admin edits
        cur.execute("SELECT max(id) m FROM p1_admin_edits")
        h = mark("edit", cur.fetchone()["m"])
        cur.execute("SELECT id, kind, target, what, status FROM p1_admin_edits WHERE id > %s ORDER BY id DESC LIMIT %s",
                    (h or 0, first if h is None else 500))
        for r in reversed(cur.fetchall()):
            new.append(("edit", str(r["id"]), r["id"], None, None, r["what"] + ("" if r["status"] == "applied" else f" ({r['status']})"),
                        {"edit": r["id"], "status": r["status"]}))
        # oldest first, so a newer event always gets a higher seq (kinds with no day go after the ones with a day)
        order = {k: i for i, k in enumerate(FEED_KINDS)}
        new.sort(key=lambda x: (x[4] if x[4] is not None else 1e9, order[x[0]], x[2]))
        for kind, key, n, sid, day, text, data in new:
            cur.execute("INSERT INTO p1_feed (kind, src_key, src_n, student_id, day, text, data) VALUES (%s,%s,%s,%s,%s,%s,%s) "
                        "ON CONFLICT (kind, src_key) DO NOTHING", (kind, key, n, sid, day, text, Jsonb(data)))


@router.get("/feed")
def feed(after: int = 0, limit: int = 50) -> dict:
    """What just happened, newest first, across answers, plan changes (with their sentence), flags, "Not this" taps,
    onboarding steps and edits. Pass back `cursor` as `after` to get only what is new. Cheap enough to poll every 5 s."""
    w = world()
    limit = max(1, min(limit, 200))
    with _feed_lock:
        _feed_discover(w)
    with db.cursor() as cur:
        cur.execute("SELECT seq, kind, student_id, day, at, text, data FROM p1_feed WHERE seq > %s ORDER BY seq DESC LIMIT %s",
                    (max(0, after), limit))
        items = [{"seq": r["seq"], "kind": r["kind"], "student": r["student_id"], "day": r["day"],
                  "at": r["at"].isoformat(timespec="seconds"), "text": r["text"], **r["data"]} for r in cur.fetchall()]
        cur.execute("SELECT coalesce(max(seq), 0) m FROM p1_feed")
        top = cur.fetchone()["m"]
    return {"title": "What just happened?", "tag": cohort_tag(w), "students": {"count": len([s for s in w.student_ids if not is_copy(s)])},
            "cursor": top if top > after else after, "count": len(items), "items": items,
            "line": f"{len(items)} new event{'s' if len(items) != 1 else ''}." if after else f"The latest {len(items)} events.",
            "empty": None if items or after else "Nothing has happened yet."}
