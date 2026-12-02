"""Tech-2's two designs that were not built (engine/ADAPTIVE_DIFFICULTY.md 4.1, experiments/retention/REPORT.md), applied
after the engine builds a week. Both are OFF by default: nothing changes for students until a switch is set, and
neither has been measured in the app yet (evals/engine_p2/before_after.py can measure them).

P1_ADAPTIVE_PICK=1 (04e §7, ADAPTIVE_DIFFICULTY 4.1): in each block, every practice question is swapped for the
  topic's question whose chance of a right answer is closest to the target (0.75 practise; 0.85 on a review block,
  never one of the topic's proof questions), on the same 3PL as start_check (checks.py). Only questions of the same
  minutes are swapped in, so the week's time and its checks stay exactly as the engine planned them.

P1_REVISION_SHARE=0.10 (retention REPORT findings 1 and 2): if the week has spare minutes, up to that share of the
  budget goes to short reviews of proven topics that are not due yet, prerequisites of this week's topics first,
  then the least certain. Each is one fresh question (micro.bridge). The share is a floor tech-2 measured on a
  simulator (10% gives most of the gain); choosing it for real students is the leads' call.
"""

from __future__ import annotations

import hashlib
import math
import os

PRACTISE_TARGET = 0.75
REVIEW_TARGET = 0.85


def adaptive_on() -> bool:
    return os.environ.get("P1_ADAPTIVE_PICK", "0") not in ("", "0", "false", "off")


def revision_share() -> float:
    try:
        return max(0.0, min(0.5, float(os.environ.get("P1_REVISION_SHARE", "0") or 0)))
    except ValueError:
        return 0.0


def _ability(s) -> float:
    return float(s.p2["theta"]) if getattr(s, "p2", None) else float(s.elo_theta)


def _chance(theta: float, item_id: str, fmt: str | None) -> tuple[float, float]:
    from prototype.api import checks, kg_read

    qid = kg_read.question_id(item_id)
    row = kg_read._row(qid) or {}
    a, b, c = checks._params(qid, fmt or row.get("format"), row.get("difficulty"))
    return c + (1.0 - c) / (1.0 + math.exp(-a * (theta - b))), c


def pick_items(block: dict, kg, states: dict, review: bool = False, sid: str = "") -> dict:
    """The block with its practice questions chosen by target chance (same minutes, no repeats within the block)."""
    micro = block["micro"]
    s = states.get(micro)
    if s is None:
        return block
    review = review or str(block.get("reason", "")).startswith("REVIEW")
    target = REVIEW_TARGET if review else PRACTISE_TARGET
    proof = set(s.passed_items) if review else set()
    theta = _ability(s)
    pool = [r for r in kg.resources_for(micro) if r.activity == "quiz_item" and r.id not in proof]
    used = {i["id"] for i in block["items"]}
    items = []
    for it in block["items"]:
        if it.get("activity") != "quiz_item":
            items.append(it)
            continue
        same = [r for r in pool if r.minutes == it["minutes"] and (r.id == it["id"] or r.id not in used)]
        if not same:
            items.append(it)
            continue

        def score(r):
            p, _ = _chance(theta, r.id, r.format)
            tie = hashlib.sha256(f"{sid}|{micro}|{r.id}".encode()).hexdigest()
            return (abs(p - target), tie)

        best = min(same, key=score)
        used.discard(it["id"])
        used.add(best.id)
        items.append(it if best.id == it["id"] else {
            "id": best.id, "activity": best.activity, "minutes": best.minutes, "passive": best.passive,
            **({"format": best.format, "time_basis": best.time_basis} if best.format else {})})
    return {**block, "items": items}


def add_revision(week: dict, kg, states: dict, share: float) -> dict:
    """Spare minutes, up to `share` of the budget, become one-question reviews of proven topics not yet due."""
    from experiments.prototype_1_3 import micro

    budget = float(week.get("budget_minutes") or 0)
    used = float(week.get("minutes") or 0)
    room = min(budget * share, budget - used)
    if room <= 0:
        return week
    blocks = list(week.get("blocks", []))
    planned = {b["micro"] for b in blocks}
    feeds = {p for b in blocks for p in kg.prereqs(b["micro"])} if hasattr(kg, "prereqs") else set()
    cands = [k for k, st in states.items()
             if st.proficiency_demonstrated and k not in planned and k in kg.micro
             and (st.next_review_day is None or st.next_review_day > float(week.get("today") or -1))]
    cands.sort(key=lambda k: (k not in feeds, states[k].lcb_25, k))
    added = []
    for k in cands:
        b = micro.bridge(k, kg, states[k], fresh=True)
        b["items"] = b["items"][:1]
        mins = sum(i["minutes"] for i in b["items"])
        if not b["items"] or mins > room:
            continue
        b["reason"] = "REVIEW"
        blocks.append(b)
        room -= mins
        used += mins
        added.append(k)
    if not added:
        return week
    return {**week, "blocks": blocks, "minutes": used, "revision": added}


def apply(week: dict, kg, states: dict) -> dict:
    """Both designs, each only when its switch is on."""
    if adaptive_on():
        due = set(week.get("reviews_due", []))
        week = {**week, "blocks": [pick_items(b, kg, states, review=b["micro"] in due) for b in week.get("blocks", [])]}
    share = revision_share()
    if share > 0:
        week = add_revision(week, kg, states, share)
    return week
