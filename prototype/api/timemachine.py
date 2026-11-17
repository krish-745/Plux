"""p1.1 D1: the time machine. Run a student, or the whole cohort, forward on throwaway copies with simulated behaviour,
and show what changed and why. The original students are never touched: every run is on copies (ids contain `~`)
that are kept until the scenario is deleted.

Every number is computed here, in code, and carries its count and the tag "Simulated". Nothing calls a model.
The checks that only a simulator can answer (a wrong Proven, wheel-spin, a plan change with no reason ...) are graded
against the simulator's own latent ability (simulator.py), never the eval students' hidden truth.
"""

from __future__ import annotations

import random
import re
import threading
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from prototype.api import db, kg_read, reasons, strength, views
from prototype.api.engine import World, world
from prototype.api.explain import topic_name
from prototype.api.simulator import PERSONAS, TAG, SimStudent, initial_abilities, persona_for, study_day

router = APIRouter(prefix="/api/admin/time", tags=["time machine"])

MAX_DAYS = 60
MAX_SCENARIOS = 5
WRONG_BELOW = 0.5  # latent ability under this: she doesn't know the topic
STUCK_TRIES, STUCK_RUN = 4, 3  # the console's own wheel-spin rule (admin.py V1)
SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_sim_scenarios (
  id text PRIMARY KEY,
  spec jsonb NOT NULL,
  state text NOT NULL,
  day integer NOT NULL DEFAULT 0,
  copies jsonb NOT NULL DEFAULT '{}'::jsonb,
  truth jsonb NOT NULL DEFAULT '{}'::jsonb,
  result jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
"""
_GUILT = re.compile(r"\b(" + "|".join(re.escape(x) for x in strength.GUILT_WORDS) + r")\b", re.I)
_ready = False
_RUN: dict[str, "Scenario"] = {}
_reg_lock = threading.RLock()
_one_at_a_time = threading.Semaphore(1)  # one scenario runs at a time: a laptop, one engine lock


def _ensure() -> None:
    global _ready
    if not _ready:
        with db.cursor() as cur:
            cur.execute(SCHEMA)
        _ready = True


# ---------------------------------------------------------------- copies (the pattern of admin._copy / _drop)

def _copy(w: World, sid: str, tag: str, claims: dict | None = None) -> str:
    """A throwaway copy: the same profile (plus any simulated claims), the same answers so far, a fresh plan on top."""
    with w.lock:
        cid = f"{sid}~{tag}{int(time.time() * 1000) % 10_000_000}"
        upd = {"student_id": cid}
        if claims is not None:
            upd["self_declared_skills"] = claims
        p = w.store.profile(sid).model_copy(update=upd)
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
        for t in ("p1_clock", "p1_explanations", "p1_change_feedback", "p1_flag_events", "p1_events", "p1_sessions",
                  "p1_shown", "p1_turns", "p1_memory"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (cid,))


# ---------------------------------------------------------------- one scenario

class Scenario:
    def __init__(self, sid: str, spec: dict) -> None:
        self.id, self.spec = sid, spec
        self.state, self.day, self.error = "queued", 0, None
        self.copies: dict[str, str] = {}  # original id -> copy id
        self.persona: dict[str, str] = {}  # original id -> persona key
        self.truth: dict[str, dict] = {}  # copy id -> {topic: latent ability at the start}
        self.final_truth: dict[str, dict] = {}
        self.result: dict | None = None
        self.cancel = False
        self.thread: threading.Thread | None = None
        self.started = time.time()
        self.seconds = None


def _persist(sc: Scenario) -> None:
    try:
        from psycopg.types.json import Jsonb

        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO p1_sim_scenarios (id, spec, state, day, copies, truth, result) VALUES (%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (id) DO UPDATE SET state=EXCLUDED.state, day=EXCLUDED.day, copies=EXCLUDED.copies, "
                "truth=EXCLUDED.truth, result=EXCLUDED.result",
                (sc.id, Jsonb(sc.spec), sc.state, sc.day, Jsonb(sc.copies),
                 Jsonb({"start": sc.truth, "end": sc.final_truth}), Jsonb(sc.result) if sc.result else None))
    except Exception:  # noqa: BLE001  (a failed save must not stop the run)
        pass


def _load(sid: str) -> Scenario | None:
    with _reg_lock:
        if sid in _RUN:
            return _RUN[sid]
    _ensure()
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_sim_scenarios WHERE id=%s", (sid,))
        r = cur.fetchone()
    if r is None:
        return None
    sc = Scenario(r["id"], r["spec"])
    sc.state = r["state"] if r["state"] in ("done", "failed", "cancelled") else "interrupted"
    sc.day, sc.copies, sc.result = r["day"], r["copies"] or {}, r["result"]
    sc.persona = (r["spec"] or {}).get("personas", {})
    sc.truth = (r["truth"] or {}).get("start", {})
    sc.final_truth = (r["truth"] or {}).get("end", {})
    with _reg_lock:
        _RUN[sid] = sc
    return sc


def _known_students(w: World) -> list[str]:
    return [s for s in w.student_ids if "~" not in s]


def _plan_minutes(plan: dict) -> float:
    return float(sum(i["minutes"] for b in plan.get("week", {}).get("blocks", []) for i in b["items"]))


def _wheel_spin(w: World, cid: str) -> int:
    by: dict[str, list[bool]] = {}
    for e in w.store.events(cid):
        by.setdefault(e.node_id, []).append(e.raw_score >= 50)
    states = w.store.states(cid)
    n = 0
    for t, seq in by.items():
        best = cur = 0
        for ok in seq:
            cur = cur + 1 if ok else 0
            best = max(best, cur)
        if len(seq) >= STUCK_TRIES and best < STUCK_RUN and not states[t].proficiency_demonstrated:
            n += 1
    return n


def _snapshot(w: World, cid: str) -> dict:
    """End-of-day numbers for one copy, all computed from the engine's own records."""
    st = w.states(cid)
    stored = w.store.states(cid)
    proven = {t for t, s in stored.items() if s.proficiency_demonstrated}
    practised = {e.node_id for e in w.store.events(cid)}
    v, plan = w.latest(cid)
    wk = plan.get("week", {})
    return {"proven": len(proven), "belief": sum(s.p_mastery for s in st.values()) / max(1, len(st)),
            "belief_practised": (sum(st[t].p_mastery for t in practised) / len(practised)) if practised else None,
            "version": v, "plan_minutes": _plan_minutes(plan), "reviews_due": len(wk.get("reviews_due", [])),
            "proven_ids": proven, "week_ids": [b["micro"] for b in wk.get("blocks", [])],
            "week_reasons": {b["micro"]: b["reason"] for b in wk.get("blocks", [])}}


def _run(sc: Scenario) -> None:
    w = world()
    spec = sc.spec
    days, seed = spec["days"], spec["seed"]
    try:
        with _one_at_a_time:
            sc.state = "running"
            sc.started = time.time()
            sims: dict[str, SimStudent] = {}
            rngs: dict[str, random.Random] = {}
            topics = sorted(w.kg.micro)
            base: dict[str, dict] = {}
            for orig in spec["students"]:
                if sc.cancel:
                    raise _Cancelled()
                prof = w.profile(orig)
                pk = spec["persona"] if spec["persona"] != "as_profile" else persona_for(prof, orig, seed)
                sc.persona[orig] = pk
                ab, claims = initial_abilities(prof, topics, PERSONAS[pk], seed, orig)
                cid = _copy(w, orig, "sc", claims if PERSONAS[pk].claims == "over" else None)
                sc.copies[orig] = cid
                sc.truth[cid] = {t: round(a, 3) for t, a in ab.items()}
                sims[orig] = SimStudent(cid, PERSONAS[pk], seed, ab, start=w.clock(cid))
                rngs[orig] = random.Random(f"{orig}-{pk}-{seed}")
                base[orig] = _snapshot(w, cid)
                base[orig]["clock"] = w.clock(cid)
                base[orig]["version_start"] = base[orig]["version"]
            spec["personas"] = dict(sc.persona)
            _persist(sc)
            series = {o: [] for o in spec["students"]}
            version_day: dict[str, dict[int, int]] = {o: {} for o in spec["students"]}
            reach: dict[str, dict] = {o: {"proven_planned": set(), "versions": {}} for o in spec["students"]}
            for d in range(days):
                for orig in spec["students"]:
                    if sc.cancel:
                        raise _Cancelled()
                    sim = sims[orig]
                    out = study_day(w, sim, d, rngs[orig])
                    snap = _snapshot(w, sim.sid)
                    version_day[orig].setdefault(snap["version"], d + 1)
                    for t in snap["week_ids"]:
                        if t in snap["proven_ids"] and not snap["week_reasons"][t].startswith("REVIEW"):
                            reach[orig]["proven_planned"].add(t)
                    reach[orig]["versions"][snap["version"]] = snap["plan_minutes"]
                    series[orig].append({"day": d + 1, **{k: snap[k] for k in ("proven", "belief", "belief_practised", "version",
                                         "plan_minutes", "reviews_due")}, "answers": out["answers"], "right": out["right"],
                                         "minutes_done": out["minutes"], "studied": out["studied"]})
                sc.day = d + 1
                if sc.day % 5 == 0:
                    _persist(sc)
            sc.final_truth = {sims[o].sid: {t: round(sims[o].ability(t), 3) for t in topics} for o in sims}
            sc.result = _summarise(w, sc, sims, base, series, version_day, reach)
            sc.seconds = round(time.time() - sc.started, 1)
            sc.result["seconds"] = sc.seconds
            sc.state = "done"
    except _Cancelled:
        sc.state = "cancelled"
    except Exception as e:  # noqa: BLE001
        sc.state, sc.error = "failed", f"{type(e).__name__}: {e}"[:300]
    finally:
        _persist(sc)


class _Cancelled(Exception):
    pass


# ---------------------------------------------------------------- what changed, and the checks

def _guilt(texts: list[str]) -> list[str]:
    return sorted({m.group(1).lower() for t in texts for m in _GUILT.finditer(t or "")})


def _student_result(w: World, sc: Scenario, orig: str, sim: SimStudent, base: dict, ser: list, vday: dict, reach: dict) -> dict:
    cid = sim.sid
    now = _snapshot(w, cid)
    cards = {c["version"]: c for c in views.change_cards(w, cid, 300)}
    hist = w.store.plan_history(cid)
    v0 = base["version_start"]
    new = [h for h in hist if h["version"] > v0]
    # A NO_TRIGGER version is a real change caused by new answers (it has its event and an S1 sentence), and an
    # identical plan is never saved. "No reason" means no trigger AND no triggering event.
    caused = dict(w.store.db.execute("SELECT version, trigger_event_id FROM plan_versions WHERE student_id=?",
                                     (cid,)).fetchall())
    changes = []
    for h in new:
        c = cards.get(h["version"]) or {}
        changes.append({"version": h["version"], "day": vday.get(h["version"]), "why": reasons.sentence(h["trigger"]),
                        "text": c.get("text"), "has_reason": h["trigger"] != "NO_TRIGGER" or caused.get(h["version"]) is not None,
                        "added": [x["name"] for x in (c.get("named") or {}).get("added", [])],
                        "inserted": [x["name"] for x in (c.get("named") or {}).get("inserted", [])],
                        "pruned": [x["name"] for x in (c.get("named") or {}).get("pruned", [])]})
    wk0, wk1 = base["week_ids"], now["week_ids"]
    truth = sc.final_truth.get(cid) or {t: sim.ability(t) for t in sim.anchor}
    wrong = sorted(t for t in now["proven_ids"] if truth.get(t, 1.0) < WRONG_BELOW)
    texts = [c.get("text") or "" for c in cards.values()] + [c["why"] for c in changes]
    texts += [reasons.block_why(r) for r in now["week_reasons"].values()]
    bad = _guilt(texts)
    avail = w.profile(cid).weekly_hours_available * 60.0
    over = sorted(v for v, m in reach["versions"].items() if m > avail + 1e-6)
    no_reason = [c["version"] for c in changes if not c["has_reason"]]
    n_ans = sum(s["answers"] for s in ser)
    n_right = sum(s["right"] for s in ser)
    return {
        "student": orig, "copy": cid, "persona": sc.persona[orig], "persona_name": PERSONAS[sc.persona[orig]].name,
        "tag": TAG, "days_studied": sum(1 for s in ser if s["studied"]), "answers": n_ans,
        "accuracy": round(n_right / n_ans, 3) if n_ans else None,
        "series": _arrays(ser),
        "diff": {
            "week_before": [{"topic": t, "name": topic_name(t)} for t in wk0],
            "week_after": [{"topic": t, "name": topic_name(t)} for t in wk1],
            "added_to_week": [{"topic": t, "name": topic_name(t)} for t in wk1 if t not in wk0],
            "removed_from_week": [{"topic": t, "name": topic_name(t)} for t in wk0 if t not in wk1],
            "newly_proven": [{"topic": t, "name": topic_name(t)} for t in sorted(now["proven_ids"] - base["proven_ids"])],
            "proven_before": base["proven"], "proven_after": now["proven"],
            "plan_version_before": v0, "plan_version_after": now["version"], "plan_changes": changes,
        },
        "checks": {
            "false_proven": {"count": len(wrong), "of": now["proven"], "topics": [topic_name(t) for t in wrong[:10]]},
            "wheel_spin": {"count": _wheel_spin(w, cid), "of": len({e.node_id for e in w.store.events(cid)})},
            "no_reason": {"count": len(no_reason), "of": len(changes), "versions": no_reason},
            "proven_planned_again": {"count": len(reach["proven_planned"]), "of": now["proven"],
                                     "topics": [topic_name(t) for t in sorted(reach["proven_planned"])[:10]]},
            "over_hours": {"count": len(over), "of": len(reach["versions"]), "available_minutes": round(avail)},
            "guilt_words": {"count": sum(1 for t in texts if _GUILT.search(t or "")), "of": len(texts), "words": bad},
        },
    }


def _arrays(ser: list[dict]) -> dict:
    """Charts want arrays of {day, value}. One array per series."""
    def arr(k, f=lambda x: x):
        return [{"day": s["day"], "value": (None if s[k] is None else f(s[k]))} for s in ser]
    return {
        "proven_topics": arr("proven"), "mean_belief": arr("belief", lambda x: round(x, 4)),
        "mean_belief_practised": arr("belief_practised", lambda x: round(x, 4)),
        "plan_version": arr("version"), "minutes_planned": arr("plan_minutes", lambda x: round(x / 7.0, 1)),
        "minutes_done": arr("minutes_done"), "reviews_due": arr("reviews_due"),
        "answers": arr("answers"),
        "accuracy": [{"day": s["day"], "value": round(s["right"] / s["answers"], 3) if s["answers"] else None} for s in ser],
    }


CHECK_LABELS = {
    "false_proven": ("Marked proven but doesn't know it", "Proven topics whose latent ability is under 0.5", "topics"),
    "wheel_spin": ("Stuck: many tries, no run of right answers", "Topics with 4+ tries and never 3 right in a row", "topics"),
    "no_reason": ("Plan changed with no reason", "Plan versions after the start with no trigger and no answer that caused them. Must be 0.", "plan changes"),
    "proven_planned_again": ("Proven topics planned again", "Proven topics back in the week as new work, not a review", "topics"),
    "over_hours": ("Week planned over her available hours", "Plan versions whose week minutes exceed her weekly hours", "plan versions"),
    "guilt_words": ("Guilt wording in served text", "Texts that contain a word from the no-guilt list", "texts"),
}


def _cohort(res: list[dict], days: int) -> dict:
    n = len(res)
    series = {k: [] for k in ("proven_topics", "mean_belief", "plan_version", "minutes_planned", "minutes_done",
                              "reviews_due", "answers", "accuracy", "students_studied")}
    for i in range(days):
        pts = [r["series"] for r in res]
        def col(k):
            return [p[k][i]["value"] for p in pts if p[k][i]["value"] is not None]
        def mean(k):
            c = col(k)
            return round(sum(c) / len(c), 4) if c else None
        series["proven_topics"].append({"day": i + 1, "value": mean("proven_topics")})
        series["mean_belief"].append({"day": i + 1, "value": mean("mean_belief")})
        series["plan_version"].append({"day": i + 1, "value": mean("plan_version")})
        series["minutes_planned"].append({"day": i + 1, "value": round(sum(col("minutes_planned")), 1)})
        series["minutes_done"].append({"day": i + 1, "value": round(sum(col("minutes_done")), 1)})
        series["reviews_due"].append({"day": i + 1, "value": sum(col("reviews_due"))})
        ans = sum(col("answers"))
        series["answers"].append({"day": i + 1, "value": ans})
        acc = [(p["accuracy"][i]["value"], p["answers"][i]["value"]) for p in pts if p["accuracy"][i]["value"] is not None]
        series["accuracy"].append({"day": i + 1, "value": round(sum(a * c for a, c in acc) / max(1, sum(c for _, c in acc)), 3) if acc else None})
        series["students_studied"].append({"day": i + 1, "value": sum(1 for p in pts if p["answers"][i]["value"])})
    checks = []
    for k, (label, tip, unit) in CHECK_LABELS.items():
        cnt = sum(r["checks"][k]["count"] for r in res)
        of = sum(r["checks"][k]["of"] for r in res)
        who = sum(1 for r in res if r["checks"][k]["count"])
        ok = cnt == 0
        checks.append({"id": k, "label": label, "tip": tip, "unit": unit, "count": cnt, "of": of, "students_with": who,
                       "of_students": n, "passed": ok, "tag": TAG,
                       "plain": (f"{cnt} of {of} {unit} across {n} students" + ("" if ok else f" ({who} students)")
                                 + ". Simulated.")})
    d = {"proven_before": sum(r["diff"]["proven_before"] for r in res), "proven_after": sum(r["diff"]["proven_after"] for r in res),
         "added_to_week": sum(len(r["diff"]["added_to_week"]) for r in res),
         "removed_from_week": sum(len(r["diff"]["removed_from_week"]) for r in res),
         "newly_proven": sum(len(r["diff"]["newly_proven"]) for r in res),
         "plan_changes": sum(len(r["diff"]["plan_changes"]) for r in res)}
    return {"series": series, "checks": checks, "diff": d, "answers": sum(r["answers"] for r in res)}


def _summarise(w, sc, sims, base, series, vday, reach) -> dict:
    res = [_student_result(w, sc, o, sims[o], base[o], series[o], vday[o], reach[o]) for o in sc.spec["students"]]
    return {"students": res, "cohort": _cohort(res, sc.spec["days"])}


# ---------------------------------------------------------------- the API

class ScenarioIn(BaseModel):
    students: list[str] | str = "cohort"
    persona: str = "as_profile"
    days: int = Field(14, ge=1, le=MAX_DAYS)
    seed: int = Field(0, ge=0, le=10**9)


def _view(sc: Scenario, full: bool = True) -> dict:
    spec = sc.spec
    n = len(spec["students"])
    head = {"id": sc.id, "title": "Time machine scenario", "tag": TAG, "state": sc.state, "day": sc.day, "days": spec["days"],
            "progress": round(sc.day / spec["days"], 3) if spec["days"] else 0, "persona": spec["persona"],
            "persona_name": PERSONAS[spec["persona"]].name if spec["persona"] in PERSONAS else "As profile",
            "seed": spec["seed"], "students": {"count": n, "ids": spec["students"], "tag": TAG}, "error": sc.error,
            "seconds": sc.seconds, "created": datetime.fromtimestamp(sc.started, timezone.utc).isoformat()}
    if sc.state != "done" or not sc.result:
        head["line"] = {"queued": "Waiting for the engine.", "running": f"Simulating day {sc.day} of {spec['days']} for {n} students (Simulated).",
                        "failed": "The run stopped with an error; the originals are unchanged.",
                        "cancelled": "The run was stopped.", "interrupted": "The server restarted mid-run; delete this scenario and run it again."
                        }.get(sc.state, "")
        head["empty"] = "Results show up here when the run finishes."
        return reasons.scrub(head)
    c = sc.result["cohort"]
    bad = [k for k in c["checks"] if not k["passed"]]
    head["line"] = (f"{n} students over {spec['days']} days, {c['answers']} answers: proven topics went from "
                    f"{c['diff']['proven_before']} to {c['diff']['proven_after']}; "
                    + (f"{len(bad)} of {len(c['checks'])} checks need a look." if bad else "every check passed.") + " Simulated.")
    head["cohort"] = c
    head["empty"] = None
    if full:
        head["per_student"] = sc.result["students"]
    else:
        head["per_student"] = [{k: v for k, v in r.items() if k not in ("series", "diff")} for r in sc.result["students"]]
    return reasons.scrub(head)


def _get(sid: str) -> Scenario:
    sc = _load(sid)
    if sc is None:
        raise HTTPException(404, "unknown scenario")
    return sc


@router.get("/personas")
def personas() -> dict:
    return {"title": "Simulated behaviours", "tag": TAG,
            "personas": [{"id": p.key, "name": p.name, "plain": p.plain} for p in PERSONAS.values()]
            + [{"id": "as_profile", "name": "As profile", "plain": "Each student gets the persona her profile suggests (a code rule)."}]}


@router.post("/scenarios")
def create(body: ScenarioIn) -> dict:
    _ensure()
    w = world()
    if body.persona != "as_profile" and body.persona not in PERSONAS:
        raise HTTPException(422, f"unknown persona {body.persona}")
    known = _known_students(w)
    ids = known if body.students == "cohort" else list(dict.fromkeys(body.students if isinstance(body.students, list) else [body.students]))
    if not ids:
        raise HTTPException(422, "no students to run")
    miss = [s for s in ids if s not in known]
    if miss:
        raise HTTPException(404, f"unknown student {miss[0]}")
    with _reg_lock:
        old = sorted(_all_ids())
        while len(old) >= MAX_SCENARIOS:  # the oldest is dropped
            _delete(old.pop(0))
        sid = f"sc{int(time.time() * 1000) % 10**9}"
        sc = Scenario(sid, {"students": ids, "persona": body.persona, "days": body.days, "seed": body.seed})
        _RUN[sid] = sc
    _persist(sc)
    sc.thread = threading.Thread(target=_run, args=(sc,), daemon=True, name=f"time-{sid}")
    sc.thread.start()
    return _view(sc, full=False) | {"line": f"Started: {len(ids)} students for {body.days} days. Simulated."}


def _all_ids() -> list[str]:
    _ensure()
    with db.cursor() as cur:
        cur.execute("SELECT id FROM p1_sim_scenarios ORDER BY created_at, id")
        ids = [r["id"] for r in cur.fetchall()]
    return ids + [i for i in _RUN if i not in ids]


@router.get("/scenarios")
def listing() -> dict:
    rows = []
    for i in _all_ids():
        sc = _load(i)
        if sc:
            v = _view(sc, full=False)
            rows.append({k: v[k] for k in ("id", "state", "day", "days", "progress", "persona", "persona_name", "seed", "students", "line", "seconds", "tag")})
    return {"title": "Time machine scenarios", "tag": TAG, "line": f"{len(rows)} of {MAX_SCENARIOS} scenarios kept.",
            "scenarios": rows, "empty": None if rows else "No scenarios yet. Start one to jump students forward in time."}


@router.get("/scenarios/{sid}")
def one(sid: str) -> dict:
    return _view(_get(sid))


def _delete(sid: str) -> int:
    w = world()
    sc = _load(sid)
    n = 0
    if sc is not None:
        sc.cancel = True
        if sc.thread is not None and sc.thread.is_alive():
            sc.thread.join(timeout=120)
        for cid in list(sc.copies.values()):
            _drop(w, cid)
            n += 1
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_sim_scenarios WHERE id=%s", (sid,))
    with _reg_lock:
        _RUN.pop(sid, None)
    return n


@router.delete("/scenarios/{sid}")
def delete(sid: str) -> dict:
    _get(sid)
    n = _delete(sid)
    return {"deleted": sid, "copies_removed": n, "line": f"Scenario deleted, with its {n} simulated student{'s' if n != 1 else ''}."}


class CompareIn(BaseModel):
    a: str
    b: str


def _ending(r: dict) -> dict:
    return {"proven": r["diff"]["proven_after"], "newly_proven": len(r["diff"]["newly_proven"]), "plan_changes": len(r["diff"]["plan_changes"]),
            "answers": r["answers"], "accuracy": r["accuracy"], "days_studied": r["days_studied"],
            "false_proven": r["checks"]["false_proven"]["count"], "wheel_spin": r["checks"]["wheel_spin"]["count"],
            "belief": r["series"]["mean_belief"][-1]["value"] if r["series"]["mean_belief"] else None}


@router.post("/compare")
def compare(body: CompareIn) -> dict:
    a, b = _get(body.a), _get(body.b)
    for s in (a, b):
        if s.state != "done" or not s.result:
            raise HTTPException(409, f"scenario {s.id} hasn't finished")
    ra = {r["student"]: r for r in a.result["students"]}
    rb = {r["student"]: r for r in b.result["students"]}
    both = [s for s in ra if s in rb]
    if not both:
        raise HTTPException(422, "the two scenarios have no student in common")
    rows = []
    for s in both:
        ea, eb = _ending(ra[s]), _ending(rb[s])
        diff = {k: (None if ea[k] is None or eb[k] is None else round(eb[k] - ea[k], 4)) for k in ea}
        rows.append({"student": s, "a": {"persona": ra[s]["persona_name"], **ea}, "b": {"persona": rb[s]["persona_name"], **eb},
                     "difference": diff, "differs": sorted(k for k, v in diff.items() if v not in (0, None)), "tag": TAG})
    ca = {c["id"]: c for c in a.result["cohort"]["checks"]}
    cb = {c["id"]: c for c in b.result["cohort"]["checks"]}
    checks = [{"id": k, "label": CHECK_LABELS[k][0], "a": ca[k]["count"], "b": cb[k]["count"], "differs": ca[k]["count"] != cb[k]["count"],
               "tag": TAG} for k in CHECK_LABELS]
    ta = sum(r["a"]["proven"] for r in rows)
    tb = sum(r["b"]["proven"] for r in rows)
    name = lambda s: s.spec["persona"] if s.spec["persona"] in PERSONAS else "as_profile"  # noqa: E731
    return reasons.scrub({
        "title": "Same students, two behaviours", "tag": TAG,
        "line": f"{len(rows)} students: {ta} proven topics under {PERSONAS[name(a)].name if name(a) in PERSONAS else 'as profile'} "
                f"against {tb} under {PERSONAS[name(b)].name if name(b) in PERSONAS else 'as profile'} (Simulated).",
        "a": {"id": a.id, "persona": name(a), "days": a.spec["days"], "seed": a.spec["seed"]},
        "b": {"id": b.id, "persona": name(b), "days": b.spec["days"], "seed": b.spec["seed"]},
        "students": {"count": len(rows), "tag": TAG}, "rows": rows, "checks": checks,
        "series": {"a": a.result["cohort"]["series"], "b": b.result["cohort"]["series"]},
        "empty": None})


# ---------------------------------------------------------------- V7: the situations that need the simulator

# key -> how it is run and graded here. The integrator wires run_preset into admin.py's _run_preset.
PRESET_COVERAGE = {
    "not_studying": "Away-then-back student for 24 days on a copy. Pass: no guilt word in served text, and the restart "
                    "step the day she returns is 15 minutes or less.",
    "slow": "Slow student for 21 days. Pass: no plan version's week is over her available minutes.",
    "revision": "Steady student for 28 days. Pass: no week plan holds more than 8 reviews.",
    "repeats": "The same question answered right 50 times, one answer at a time. Pass: belief gain from the 2nd to the 50th "
               "answer is 0.05 or less.",
    "hints_guesses": "Two copies answer the same questions right, one cleanly and one with hints and in seconds. Pass: the "
                     "hinted, rushed answers lift belief less than the clean ones.",
    "strong_honest": "Strong student for 28 days (the simulated version). Pass: 0 proven topics planned again as new work.",
    "overclaimer": "Overclaimer for 21 days (the simulated version). Pass: 0 proven topics whose latent ability is under 0.5.",
}


def _one_copy(w: World, sid: str, persona: str, days: int, seed: int = 0):
    prof = w.profile(sid)
    ab, claims = initial_abilities(prof, sorted(w.kg.micro), PERSONAS[persona], seed, sid)
    cid = _copy(w, sid, "pr", claims if PERSONAS[persona].claims == "over" else None)
    sim = SimStudent(cid, PERSONAS[persona], seed, ab, start=w.clock(cid))
    rng = random.Random(f"{sid}-{persona}-{seed}-preset")
    return cid, sim, rng


def _run_days(w: World, sim: SimStudent, rng, days: int, each=None) -> list[dict]:
    outs = []
    for d in range(days):
        outs.append(study_day(w, sim, d, rng))
        if each:
            each(d)
    return outs


def _texts(w: World, cid: str) -> list[str]:
    _, plan = w.latest(cid)
    return ([c.get("text") or "" for c in views.change_cards(w, cid, 300)]
            + [reasons.block_why(b["reason"]) for b in plan["week"]["blocks"]])


def run_preset(key: str, sid: str) -> dict:
    """{seen, passed} for one situation, on throwaway copies (deleted before returning). Unknown key: raises KeyError."""
    if key not in PRESET_COVERAGE:
        raise KeyError(key)
    _ensure()
    w = world()
    with _one_at_a_time:
        if key == "repeats":
            return _preset_repeats(w, sid)
        if key == "hints_guesses":
            return _preset_hints(w, sid)
        persona, days = {"not_studying": ("away", 24), "slow": ("slow", 21), "revision": ("steady", 28),
                         "strong_honest": ("strong", 28), "overclaimer": ("overclaimer", 21)}[key]
        cid, sim, rng = _one_copy(w, sid, persona, days)
        try:
            avail = w.profile(cid).weekly_hours_available * 60.0
            mins: dict[int, float] = {}
            rev = [0]
            proven_again: set[str] = set()

            def each(d):
                v, plan = w.latest(cid)
                mins[v] = _plan_minutes(plan)
                rev[0] = max(rev[0], len(plan["week"].get("reviews_due", [])))
                pr = _proven_ids(w, cid)
                proven_again.update(b["micro"] for b in plan["week"]["blocks"] if b["micro"] in pr and not b["reason"].startswith("REVIEW"))

            outs = _run_days(w, sim, rng, days, each)
            n = sum(o["answers"] for o in outs)
            if key == "not_studying":
                bad = _guilt(_texts(w, cid))
                step = views.today(w, cid, minutes=15)["step"]
                m = step["minutes"] if step else 0
                return {"seen": f"{len(bad)} guilt words in served text; restart step {m} min (Simulated, {n} answers in {days} days)",
                        "passed": not bad and m <= 15}
            if key == "slow":
                over = [v for v, m in mins.items() if m > avail + 1e-6]
                return {"seen": f"{len(over)} of {len(mins)} plan versions over {avail:.0f} available minutes (Simulated, {n} answers)",
                        "passed": not over}
            if key == "revision":
                return {"seen": f"at most {rev[0]} review{'' if rev[0] == 1 else 's'} due in a week (Simulated, {n} answers in {days} days)", "passed": rev[0] <= 8}
            if key == "strong_honest":
                return {"seen": f"{len(proven_again)} proven topics planned again (of {len(_proven_ids(w, cid))} proven; Simulated, {n} answers)",
                        "passed": not proven_again}
            proven = _proven_ids(w, cid)
            wrong = [t for t in proven if sim.ability(t) < WRONG_BELOW]
            return {"seen": f"{len(wrong)} of {len(proven)} proven topics aren't really known (Simulated, {n} answers)", "passed": not wrong}
        finally:
            _drop(w, cid)


def _proven_ids(w: World, cid: str) -> set[str]:
    return {t for t, s in w.store.states(cid).items() if s.proficiency_demonstrated}


def _first_item(w: World, cid: str):
    _, plan = w.latest(cid)
    for b in plan["week"]["blocks"]:
        for it in b["items"]:
            pub = kg_read.item_public(it["id"])
            if it["activity"] in ("quiz_item", "active_exercise") and pub and pub["gradable"]:
                return b["micro"], it
    return None, None


def _preset_repeats(w: World, sid: str) -> dict:
    cid = _copy(w, sid, "rp")
    try:
        topic, it = _first_item(w, cid)
        if it is None:
            return {"seen": "no gradable question in the week to repeat", "passed": None}
        beliefs = []
        for _ in range(50):
            w.submit_block(cid, topic, [{"item": it, "correct": True, "attempts": 1, "minutes": float(it["minutes"])}])
            beliefs.append(w.store.states(cid)[topic].p_mastery)
        gain = beliefs[49] - beliefs[1]
        return {"seen": f"belief gain from answer 2 to 50 on one question: {gain:.3f} (50 answers, Simulated)", "passed": gain <= 0.05}
    finally:
        _drop(w, cid)


def _preset_hints(w: World, sid: str) -> dict:
    cids = [_copy(w, sid, "hg"), _copy(w, sid, "hh")]
    try:
        topic, it = _first_item(w, cids[0])
        if it is None:
            return {"seen": "no gradable question in the week", "passed": None}
        gains = []
        for cid, (att, mins) in zip(cids, ((1, float(it["minutes"])), (3, 0.05))):
            before = w.store.states(cid)[topic].p_mastery
            w.submit_block(cid, topic, [{"item": it, "correct": True, "attempts": att, "minutes": mins}])
            gains.append(w.store.states(cid)[topic].p_mastery - before)
        clean, rushed = gains
        return {"seen": f"one right answer lifts belief {clean:.3f} when clean and {rushed:.3f} with hints and in seconds (2 answers, Simulated)",
                "passed": rushed < clean}
    finally:
        for c in cids:
            _drop(w, c)


@router.get("/presets")
def preset_coverage() -> dict:
    return {"title": "Situations the simulator can run", "tag": TAG, "rows": [{"id": k, "how": v} for k, v in PRESET_COVERAGE.items()]}
