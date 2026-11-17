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

from experiments.prototype_1 import realdata as R
from prototype.api import behaviour, db, feedback, flags, reasons, views
from prototype.api.config import ROOT
from prototype.api.engine import World, world
from prototype.api.explain import goal_name, topic_name

router = APIRouter(prefix="/api/admin", tags=["admin console"])

AWAY_DAYS = 7  # "away past their limit": no answer for a week
STUCK_TRIES = 4  # many tries ...
STUCK_RUN = 3  # ... and never three right in a row
WRONG_BELOW = 0.5  # hidden truth under this: the student doesn't know the topic
HIDDEN = ROOT / "evals" / "students" / "hidden"
OUT = ROOT / "evals" / "out"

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
    return world()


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
        return {r["student_id"] for r in cur.fetchall()}


def label_of(w: World, sid: str) -> str:
    """"CS year 2 · 6 h/week · goal: SDE", with the id kept small beside it (Part 4 P1 #9)."""
    p = w.profile(sid)
    return f"{p.programme.upper()} year {p.year} · {p.weekly_hours_available:g} h/week · goal: {goal_name(p.goal_id)}"


# ---------------------------------------------------------------- copies (never the original)

def _copy(w: World, sid: str, tag: str) -> str:
    """A throwaway copy of a student: the same profile, the same answers so far, a fresh plan on top of them."""
    with w.lock:
        n = int(time.time() * 1000) % 10_000_000
        cid = f"{sid}~{tag}{n}"
        p = w.store.profile(sid).model_copy(update={"student_id": cid})
        w.set_clock(cid, 0.0)
        w._at(cid)
        w.store.add_student(p)
        w.store.db.commit()
        w.buddy.initial_plan(cid)
        evs = [e.model_copy(update={"student_id": cid}) for e in w.store.events(sid)]
        if evs:
            w._at(cid)
            w.buddy.process_events(evs)
        w.set_clock(cid, w.clock(sid))
        return cid


def _drop(w: World, cid: str) -> None:
    with w.lock:
        for t in ("students", "evidence_log", "student_skill_state", "plan_versions"):
            w.store.db.execute(f"DELETE FROM {t} WHERE student_id=?", (cid,))
        w.store.db.commit()
    with db.cursor() as cur:
        for t in ("p1_clock", "p1_explanations", "p1_change_feedback", "p1_flag_events", "p1_events"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (cid,))


def _week(w: World, sid: str) -> list[dict]:
    _, plan = w.latest(sid)
    return [{"topic": b["micro"], "name": topic_name(b["micro"]), "minutes": round(sum(i["minutes"] for i in b["items"])),
             "why": reasons.block_words(b["reason"])} for b in plan.get("week", {}).get("blocks", [])]


# ---------------------------------------------------------------- V1: who needs attention?

def _hidden_truth(w: World, sid: str) -> dict[str, float] | None:
    f = HIDDEN / f"{sid}.yaml"
    if not w.is_seed(sid) or not f.exists():
        return None
    return R.leaf_truth(R.load_yaml(f), w.c2l, sorted(w.kg.micro), 0)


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
    hist = w.store.plan_history(sid)
    bare = [h["version"] for h in hist if h["trigger"] == "NO_TRIGGER"]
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
        not_this = {r["student_id"]: r["n"] for r in cur.fetchall()}
    held = {r["student_id"] for r in flags.review_list()["flags"] if r["status"] == "held"}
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
    fl = flags.review_list()
    return {
        "title": "Who needs attention?", "line": line,
        "students": {"count": n, "simulated": sim, "tag": "Simulated" if sim == n else "Mixed"},
        "groups": [{"kind": k, "label": LABELS[k][0], "tip": LABELS[k][1], "count": counts[k], "of": n}
                   for k in SEVERITY],
        "rows": rows,
        "not_this": {**fb, "of_students": n, "rows": feedback.admin_feedback()["rows"][:20]
                     },
        "flags": {"held": fl["held"], "open": [f for f in fl["flags"] if f["status"] != "cleared"][:20],
                  "of_students": n},
        "empty": None if rows else "Nobody is flagged. Students show up here when they have no plan, get stuck, "
                                   "have a plan change with no reason, are marked proven wrongly, or go away.",
    }


# ---------------------------------------------------------------- V2: what happened to this student?

def _onboarding_rows(sid: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, facts, check_state FROM p1_onboarding WHERE student_id=%s", (sid,))
        r = cur.fetchone()
    if r is None:
        return []
    facts = r["facts"] or {}
    rows = []
    for k, v in facts.items():
        val = v.get("value") if isinstance(v, dict) and "value" in v else v
        if k == "who" or val in (None, "", [], {}):
            continue  # a display name is for the student's own screens, not for the journey list
        text = ", ".join(map(str, val)) if isinstance(val, list) else (json.dumps(val) if isinstance(val, dict) else str(val))
        rows.append({"label": k.replace("_", " ").capitalize(), "value": text[:160]})
    rows.append({"label": "Check questions asked", "value": str(len((r["check_state"] or {}).get("asked", [])))})
    rows.append({"label": "_draft", "value": r["id"]})
    return rows


@router.get("/journey/{sid}")
def journey(sid: str) -> dict:
    """V2. Onboarding, each answer, each plan change with its sentence and her tap, and the flags."""
    w = _known(sid)
    tagged = _tagged_sessions()
    onboard = _onboarding_rows(sid)
    draft = next((r["value"] for r in onboard if r["label"] == "_draft"), None)
    onboard = [r for r in onboard if r["label"] != "_draft"]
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
    at = {e.event_id: i for i, e in enumerate(timeline)}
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
        "onboarding": onboard or [
            {"label": "Source", "value": "Seed profile" if w.is_seed(sid) else "No onboarding record"},
            {"label": "Programme and year", "value": f"{p.programme.upper()} year {p.year}"},
            {"label": "Goal", "value": goal_name(p.goal_id)},
            {"label": "Hours a week", "value": f"{p.weekly_hours_available:g}"},
            {"label": "Skills claimed", "value": str(len(p.self_declared_skills))},
        ],
        "timeline": out, "flags": fl, "behaviour": behaviour.replay(sid) | {"items": None},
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
        line, empty = "No run yet.", "Press Run all. It runs the quick checks here with no model and no outbound call, which takes about a minute."
    else:
        empty = None
        line = (f"{n} checks. {len(down)} got worse, {sum(1 for r in rows if r['move'] == 'up')} got better, "
                f"{sum(1 for r in rows if r['move'] in ('same', 'new'))} stayed or are new"
                + (f", compared with the last green run on {last_green['at'][:10]}." if last_green else ", and there is no earlier green run to compare with."))
    return {"title": "Did the last change make things better or worse?", "line": line, "tag": "Simulated",
            "students": {"count": len(_w().seed_ids), "tag": "Simulated"},
            "at": this["at"] if this else None, "last_green_at": last_green["at"] if last_green else None,
            "tolerance": TOLERANCE, "rows": rows, "job": _job, "empty": empty}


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
    ("admin_edit", "Admin edit mid-run", "A score edit re-plans, and the plan says why", "A new plan version with the reason \"the catalogue changed\"", True),
    ("low_cgpa", "Low CGPA", "Backlogs first, credit load within the cap", "0 plans over the cap; backlog planned within 4 weeks", False),
    ("not_studying", "Not studying", "Nothing piles up while away; a short restart session", "No guilt wording; restart 15 min or less", False),
    ("slow", "Studies slowly", "Fluency practice appears; week sized to real pace", "Planned minutes within available minutes", False),
    ("revision", "Needs revision", "Review cards on the ladder dates", "8 reviews a week or fewer", False),
    ("repeats", "Same question 50 times", "The picker doesn't re-serve it; no mastery inflation", "Gain from repeats 2 to 50 is 0.05 or less", False),
    ("hints_guesses", "Hint and guess habits", "Guided mode; fast wrong answers count less", "Weights as specified", False),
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
    """V7. The lead's presets as rows. Three can run today; the rest say they need the behaviour simulator."""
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
