"""What Today's step line says about the evidence: how many right answers still prove the topic, and what the last
answer showed. Numbers come from the live engine (CoreLoop) when it has seen the topic, else from the host state."""

from __future__ import annotations

from prototype.api import db

# CoreLoop's bar (experiments/core_loop_final/core.py): two clean passes from two question families, then one fresh
# unaided confirm. The S2 score must also be ready, so this is the least number of right answers, not a promise.
CLEAN_PASSES = 2
PROOF_RIGHT_ANSWERS = CLEAN_PASSES + 1


def _clean_passes(sid: str, topic: str) -> int:
    with db.cursor() as cur:
        cur.execute("SELECT mastery FROM cl_skill_state WHERE learner_id=%s AND skill_id=%s", (sid, topic))
        r = cur.fetchone()
    return int((r["mastery"] or {}).get("clean", 0)) if r else 0


def checks_needed(w, sid: str, topic: str, state) -> int:
    """The least number of right answers that would prove the topic from here (0 when it is proven)."""
    from experiments.core_loop_final.core import CONFIRM
    from prototype.api import core_loop_runtime

    if state is not None and state.proficiency_demonstrated:
        return 0
    if not core_loop_runtime.enabled():  # the D017 host rule: two passes on different questions
        return max(0, CLEAN_PASSES - len(state.passed_items)) if state is not None else CLEAN_PASSES
    v = core_loop_runtime.views_for(w, sid).get(topic)
    if v is None:
        return PROOF_RIGHT_ANSWERS
    if v["status"] == "proven":
        return 0
    if v.get("pending") == CONFIRM or v.get("wants_confirm"):
        return 1
    return PROOF_RIGHT_ANSWERS - min(CLEAN_PASSES, _clean_passes(sid, topic))


def _showed(correct: bool, hints: int, revealed: bool, need: int) -> str:
    if correct and not hints and not revealed:
        what = "right first time, unaided"
    elif correct:
        what = "right with help, so it counts for less"
    elif revealed:
        what = "missed, and the answer was shown"
    else:
        what = "missed, so this topic needs another go"
    tail = "" if need == 0 else (f", {need} more right answer to prove it" if need == 1
                                 else f", at least {need} more right answers to prove it")
    return what + tail


def last_answer(w, sid: str, topic: str, need: int) -> dict | None:
    """{correct, when (ISO date), showed (one plain clause)} for the newest graded answer on the topic, or None."""
    from prototype.api import calendar_student

    with db.cursor() as cur:
        cur.execute("SELECT first_correct, final_correct, hints, revealed, at FROM cl_answer_log "
                    "WHERE learner_id=%s AND skill_id=%s ORDER BY at DESC, id DESC LIMIT 1", (sid, topic))
        r = cur.fetchone()
    if r:
        correct = bool(r["first_correct"])
        return {"correct": correct, "when": r["at"].date().isoformat(),
                "showed": _showed(correct, int(r["hints"] or 0), bool(r["revealed"]), need)}
    events = [e for e in w.store.events(sid)
              if e.node_id == topic and not e.calibration_check and not e.withdrawn and e.item_id]
    if not events:
        return None
    e = max(events, key=lambda x: (x.timestamp_days, x.event_id))
    correct = e.raw_score >= 100 and e.attempts == 1
    return {"correct": correct, "when": calendar_student.date_of_day(w, sid, e.timestamp_days),
            "showed": _showed(e.raw_score >= 100, e.attempts - 1, False, need)}


def annotate(w, sid: str, step: dict | None) -> dict | None:
    """Add checks_needed and last_answer to a Today step (a week block view), in place. Additive; a step with no topic
    is left as it is."""
    if not step or not step.get("topic"):
        return step
    state = w.states(sid).get(step["topic"])
    need = checks_needed(w, sid, step["topic"], state)
    step.update(checks_needed=need, last_answer=last_answer(w, sid, step["topic"], need))
    return step
