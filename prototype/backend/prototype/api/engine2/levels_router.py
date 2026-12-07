"""Admin lab views of a student's levels (R-024) and answer evidence (R-031).

Read-only. Live skill states own proof. DATA's active release provides supply and the Advanced policy.
"""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, HTTPException

from bank.mocks.bands import advanced_allowed, band_of
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.normalizer import normalize_signal
from prototype.api import explain, flags, kg_read, mock_bank, outside_work, retrieve
from prototype.api.engine import world
from prototype.api.engine2 import events_v2, levels

router = APIRouter(prefix="/engine2", tags=["engine2-levels"])
SHORT = "not enough questions yet"


def present_level(passes, proven, receipt, policy, loop_level: str | None = None, loop_seen: bool = False):
    """Combine live proof and attempts with the release's supply and configured badge rules. Where the core loop has
    answers on the topic (loop_seen), its two levels decide: Proven is Intermediate, Advanced proven is Advanced."""
    bank = levels.Bank(**receipt["counts"]) if receipt else levels.Bank()
    allowed = receipt["levels_allowed"] if receipt else dict.fromkeys(levels.LABEL, False)
    target = receipt["target_level"] if receipt else "none"
    checkable = bool(receipt and receipt["level_allowed"])
    minimum = policy["minimum_distinct_items"]
    passed = {p.question_id for p in passes if p.correct and p.weight > 0}
    hard = {p.question_id for p in passes if p.correct and p.weight > 0 and p.in_window and p.band == "hard"}
    rule = policy["advanced"]
    timed = any(p.correct and p.weight > 0 and p.in_window and p.modality in rule["timed_modalities"]
                and rule["timed_band"] in ("any", p.band) for p in passes)
    if loop_seen:
        intermediate = loop_level in ("proven", "advanced") and allowed["intermediate"]
        advanced = loop_level == "advanced" and allowed["advanced"]
    else:
        intermediate = proven and allowed["intermediate"]
        advanced = bool(receipt and advanced_allowed(passes, intermediate=intermediate,
                                                     unit_receipt=receipt, policy=policy))
    beginner = allowed["beginner"] and len(passed) >= minimum
    attained = "advanced" if advanced else "intermediate" if intermediate else "beginner" if beginner else "none"
    status = {}
    for name in levels.LABEL:
        if not allowed[name]:
            status[name] = {"status": "not_checkable_yet", "line": SHORT}
        else:
            status[name] = {"status": "held" if levels.ORDER[attained] >= levels.ORDER[name] else "not_yet"}
    status["beginner"]["passes"] = min(len(passed), minimum)
    status["advanced"].update(hard_passes=min(len(hard), rule["hard_passes"]), timed_or_mixed=timed)
    asks = {"level": target, "line": "Read only: no test yet" if target == "read_only" else ""}
    if target in levels.LABEL:
        asks = {"level": target, "line": f"Goal asks for {levels.LABEL[target]}"}
        if not checkable:
            asks["availability_line"] = SHORT
    offer = None
    if attained == "beginner" and allowed["intermediate"]:
        offer = {"band": policy["level_bands"]["intermediate"][0], "why": "Work toward Intermediate."}
    elif intermediate and not advanced and target == "advanced" and checkable:
        offer = {"band": "hard", "timed": True, "why": "A timed hard question counts toward Advanced."}
    return {"level": attained, "label": levels.LABEL.get(attained, "Not started" if any(allowed.values()) else SHORT),
            "levels": status, "goal_asks": asks, "gap": levels.ORDER.get(target, 0) > levels.ORDER[attained],
            "offer": offer, "untested": list(levels.UNTESTED), "level_allowed": checkable,
            "band_counts": {name: getattr(bank, name) for name in levels.BANDS}}


def _passes(topic, events, state, now, release):
    due = state.next_review_day if state and state.proficiency_demonstrated else None
    ladder = settings.ACTIVE["review_ladder"]
    duration = ladder[min(state.review_k, len(ladder) - 1)] if due is not None and ladder else None
    for event in events:
        if not event.item_id:
            continue
        qid = kg_read.question_id(event.item_id)
        item = release.supply.items.get(qid)
        if item is None or topic not in release.supply.tests.get(qid, ()):
            continue
        band = band_of(item.rank, release.policy["crosswalk"])
        score, weight, _ = normalize_signal(event)
        if band is None or score is None or score < settings.PASS_AT:
            continue
        in_window = (duration is not None and event.timestamp_days <= now < due
                     and due - event.timestamp_days <= duration + 1e-9)
        yield levels.Pass(qid, band, "mock" if event.signal_type == "final_exam" else "practice",
                          weight=weight, in_window=in_window)


@router.get("/{sid}/levels")
def lab_levels(sid: str) -> dict:
    w = world()
    events = defaultdict(list)
    with w.lock:
        if sid not in w.student_ids:
            raise HTTPException(404, f"unknown student {sid}")
        profile = w.profile(sid)
        goal = w.buddy._goal(profile)
        states, now = w.states(sid), w.clock(sid)
        for event in w.store.events(sid):
            events[event.node_id].append(event)
        release = mock_bank.active_bank(held=flags.held_questions(sid))
        receipt = release.receipts.get(retrieve.ENGINE_GOALS.get(goal.id), {}).get("units", {})
    confirmed = outside_work.confirmed_skills(sid) if outside_work.enabled() else set()
    from prototype.api import core_loop_runtime

    loop_views = core_loop_runtime.views_for(w, sid)  # {} when the loop is off
    topics = sorted(set(goal.targets) | set(w.kg.ext_goal_targets.get(goal.id, {})) | set(receipt) | set(events) | confirmed)
    units = []
    for t in topics:
        state = states.get(t)
        v = loop_views.get(t) or {}
        r = present_level(list(_passes(t, events[t], state, now, release)), bool(state and state.proficiency_demonstrated),
                          receipt.get(t), release.policy, loop_level=v.get("level"),
                          loop_seen=bool(v.get("answers")) and "level" in v)
        if t in confirmed:
            levels.apply_outside_credit(r)
        units.append({"topic": t, "name": explain.topic_name(t), **r})
    return {"student": sid, "goal": goal.name if profile.goal_id else None, "bank_release": release.version, "units": units,
            "untested": list(levels.UNTESTED)}


@router.get("/{sid}/evidence")
def lab_evidence(sid: str) -> dict:
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    result = {"student": sid, "rows": events_v2.evidence_rows(sid)}
    if outside_work.enabled():
        result["outside_work"] = outside_work.evidence(sid)
    return result
