"""The student-side progress reads: S3 strength bar, S2 "ready next", S4 "what this answer moved".

All of it is read from the engine's own states, with no model call and no new threshold:
- S3: a topic's strength is the engine's belief at the student's clock (V7's floor decay, applied by
  `store.planning_states`), so it fades with the clock whether or not she answers. "At last check" is the stored
  belief, before decay. Copy never counts days, never says overdue (PRN-08); tests/test_s3_strength.py checks it
  against GUILT_WORDS.
- S2: a topic is ready next when it isn't known yet and every prerequisite is proven or likely known, using the
  engine's own "likely known" line (`micro.MASK_BELOW` on `micro.r_orig`).
- S4: the checks toward Proven, from the engine's own gate (`GATE_N`), before and after a submit.
"""

from __future__ import annotations


from experiments.prototype_1_3 import micro as engine_micro
from experiments.prototype_1_3.kt_engine import GATE_N, proof_line
from fastapi import APIRouter, HTTPException

from prototype.api.engine import World, world
from prototype.api.explain import topic_name

router = APIRouter()

# Every string the strength bar and the progress line can show. The web reads these from the API.
COPY = {
    "strong": "Strong",
    "holding": "Holding",
    "fading": "Fading",
    "refresh": "Needs a refresh",
    "faded_note": "This fades a little after some time away from the topic. A short review brings it back.",
    "ready_title": "Ready next",
    "ready_note": "You've covered what these build on, so you can start any of them.",
    "ready_empty": "Nothing is ready to start yet. Finish a topic in your week and more will open up.",
    "not_counted": "{n} not counted yet. You flagged {them}.",
    "proven": "Proven. This topic now meets the bar.",
    "toward": "{n} of {need} checks toward Proven",
    "toward_more": "{n} of {need} checks toward Proven. It also needs {p} different questions right, and your latest one right.",
}

# words a strength bar or progress line must never use (PRN-08: no guilt, no verdict, no count of missed days)
GUILT_WORDS = ("overdue", "behind", "missed", "late", "lazy", "failed", "failure", "forgot", "forgotten", "neglect",
               "slack", "should have", "wasted", "guilt", "disappoint", "bad", "poor", "weak", "days ago",
               "falling behind", "you haven't")

BANDS = ((0.75, "strong"), (0.55, "holding"), (0.35, "fading"), (0.0, "refresh"))
KNOWN_LINE = engine_micro.MASK_BELOW


def band(value: float) -> str:
    return next(k for lo, k in BANDS if value >= lo)


def bar(raw, now) -> dict | None:
    """One topic's strength bar. `raw` is the stored belief, `now` the same belief at the student's clock."""
    if raw.assessments_taken <= 0:
        return None  # a bar shows what her answers show; a claim or a course grade has none yet
    value = round(now.predicted_mean, 3)
    at_check = round(raw.predicted_mean, 3)
    return {"value": value, "at_last_check": at_check, "faded": value < at_check - 0.004,
            "band": band(value), "words": COPY[band(value)]}


def core_states(w, sid):
    """Host topic states with the core loop's mastery and Proven level on them: World.states already lays the core
    loop over every read (engine._core_loop_overlay), so this is that read."""
    return w.states(sid)


def known(s) -> bool:
    """Proven, or likely known by the engine's own line."""
    return bool(s.proficiency_demonstrated or engine_micro.r_orig(s) >= KNOWN_LINE)


def ready_next(w: World, sid: str, limit: int = 8) -> dict:
    """Topics not known yet whose every prerequisite is proven or likely known. Goal topics first."""
    states = core_states(w, sid)
    p = w.profile(sid)
    if w.store.latest_plan(sid) is None:
        return {"topics": [], "total": 0, "title": COPY["ready_title"], "note": COPY["ready_note"],
                "empty": COPY["ready_empty"], "goal": None}
    g = w.buddy._goal(p)
    this_week = {b["micro"] for b in w.latest(sid)[1].get("week", {}).get("blocks", [])}
    if g.targets:
        pool = list(g.targets)
    elif not p.goal_id:
        pool = sorted(w.kg.micro)
    else:
        pool = sorted(this_week)
    out = []
    for t in pool:
        s = states.get(t)
        if s is None or known(s):
            continue
        pre = w.kg.prereqs(t)
        if all(known(states[x]) for x in pre if x in states):
            out.append({"topic": t, "name": topic_name(t), "in_week": t in this_week, "for_goal": t in g.targets,
                        "prerequisites": len(pre)})
    out.sort(key=lambda r: (not r["in_week"], -(g.weights.get(r["topic"], 1.0)), r["name"]))
    return {"topics": out[:limit], "total": len(out), "title": COPY["ready_title"], "note": COPY["ready_note"],
            "empty": COPY["ready_empty"], **({"goal": None} if not p.goal_id else {})}


def snapshot(w: World, sid: str, topic: str) -> dict:
    return snapshot_of(core_states(w, sid)[topic])


def snapshot_of(s) -> dict:
    out = {"checks": s.assessments_taken, "checks_needed": GATE_N, "distinct_passes": len(s.passed_items),
           "passes_needed": 2, "proven": bool(s.proficiency_demonstrated), "last_missed": s.consecutive_misses > 0}
    line = proof_line(s)  # Proof-3: why it is Proven, or why not yet (confident_elo only)
    if line:
        out["evidence"] = line["words"]
    return out


def moved(topic: str, before: dict, after: dict, held: int = 0) -> dict:
    """S4: what these answers did to the checks toward Proven. Numbers are the engine's, words are ours."""
    n = min(after["checks"], after["checks_needed"])
    if "evidence" in after:
        words = after["evidence"]
    elif after["proven"]:
        words = COPY["proven"]
    elif after["checks"] >= after["checks_needed"]:
        words = COPY["toward_more"].format(n=n, need=after["checks_needed"], p=after["passes_needed"])
    else:
        words = COPY["toward"].format(n=n, need=after["checks_needed"])
    note = COPY["not_counted"].format(n=held, them="it" if held == 1 else "them") if held else None
    return {"topic": topic, "name": topic_name(topic), "before": before, "after": after, "words": words,
            "gained": after["checks"] - before["checks"], "note": note}


@router.get("/api/students/{sid}/ready-next")
def ready_next_route(sid: str) -> dict:
    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return ready_next(w, sid)
