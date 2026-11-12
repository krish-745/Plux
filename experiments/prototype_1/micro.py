"""Module 8: weekly micro-topic plan, remediation (RA4KT + TSPP, or the plain baseline) and bundle packing.

RA4KT here follows the notes' spec A (adaptation_implementation.md), per the notes and not
checked against the RA4KT paper. It is deterministic: fixed initial values, 25 fixed steps.
"""

from __future__ import annotations

import math

from experiments.prototype_1.graph import Goal, KnowledgeGraph
from experiments.prototype_1.schemas import SkillKTState, StudentProfile
from experiments.prototype_1.stats import logit, sigmoid

MASK_BELOW = 0.70
BETA_LINK = 2.0
GAMMA_D = 0.7
STEPS = 25
ETA = 0.25
LAMBDA_CONS = 0.1
LAMBDA_COH = 0.001
READY = 0.80
BRIDGE_MINUTES = 15


def r_orig(s: SkillKTState) -> float:
    """A topic's current level for RA4KT: the 25th-percentile bound, so an unassessed prior is not 'mastered'."""
    return s.lcb_25


# ---- remediation path ----


def baseline_path(target: str, kg: KnowledgeGraph, states: dict[str, SkillKTState]) -> list[str]:
    """Every unmastered ancestor, foundations first, then the target."""
    weak = [k for k in kg.prereqs(target) if not states[k].proficiency_demonstrated and r_orig(states[k]) < MASK_BELOW]
    return weak + [target]


def ra4kt_select(
    target: str,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    beta_link: float = BETA_LINK,
    gamma_d: float = GAMMA_D,
) -> dict:
    """Spec A. Returns the chosen prerequisites, plus the numbers behind them for the explanation."""
    hist = kg.prereqs(target)
    T = max(1, len(hist))
    ro = {k: r_orig(states[k]) for k in hist}
    mask = {k: (ro[k] < MASK_BELOW and not states[k].proficiency_demonstrated) for k in hist}
    w = {k: math.exp(-gamma_d * kg.distance(k, target)) for k in hist}
    base = logit(states[target].p_mastery)
    r = {k: (0.5 if mask[k] else ro[k]) for k in hist}

    def f(rr: dict[str, float], keys) -> float:
        return sigmoid(base + beta_link * sum(w[k] * (rr[k] - ro[k]) for k in keys))

    masked = [k for k in hist if mask[k]]
    for _ in range(STEPS):
        fk = f(r, masked)
        for k in masked:
            d = kg.distance(k, target)
            grad = (
                -(1 - fk) * beta_link * w[k]
                + 2 * LAMBDA_CONS / T * (r[k] - ro[k])
                + 2 * LAMBDA_COH / T * (r[k] - ro[k]) * d
            )
            r[k] = min(1.0, max(0.0, r[k] - ETA * grad))
    contrib = sorted(masked, key=lambda k: (-w[k] * (r[k] - ro[k]), kg.distance(k, target), k))
    contrib = [k for k in contrib if r[k] > ro[k]]
    chosen: list[str] = []
    for k in contrib:
        chosen.append(k)
        if f(r, chosen) >= READY:
            break
    return {
        "selected": chosen,
        "f_before": sigmoid(base),
        "f_after": f(r, chosen),
        "r_cf": {k: round(r[k], 4) for k in masked},
        "weights": {k: round(w[k], 4) for k in masked},
    }


def tspp_order(target: str, selected: list[str], kg: KnowledgeGraph) -> tuple[list[str], bool]:
    """Greedy nearest-neighbour path from the target over selected topics, reversed (foundations first).

    Returns (order, repaired): if the greedy order breaks a prerequisite, fall back to topological order.
    """
    left = sorted(set(selected) - {target})
    path, cur = [target], target
    while left:
        nxt = min(left, key=lambda k: (kg.distance(cur, k), k))
        path.append(nxt)
        left.remove(nxt)
        cur = nxt
    order = list(reversed(path))
    pos = {k: i for i, k in enumerate(order)}
    ok = all(pos[a] < pos[b] for b in order for a in kg.prereqs(b) if a in pos)
    if ok:
        return order, False
    topo = [k for k in kg.topo_micro() if k in pos]
    return topo, True


def remediation_path(target: str, kg: KnowledgeGraph, states: dict[str, SkillKTState], method: str = "ra4kt") -> dict:
    if method == "baseline":
        return {"method": "baseline", "path": baseline_path(target, kg, states)}
    sel = ra4kt_select(target, kg, states)
    order, repaired = tspp_order(target, sel["selected"], kg)
    return {"method": "ra4kt", "path": order, "tspp_repaired": repaired, **sel}


# ---- weekly plan ----


def bundle(micro: str, kg: KnowledgeGraph, profile: StudentProfile, reason: str) -> dict:
    res = kg.resources_for(micro)
    passive = [r for r in res if r.passive]
    preferred = [r for r in passive if r.activity in profile.preferred_modalities] or passive
    pick = (
        preferred[:1]
        + [r for r in res if r.activity == "active_exercise"][:1]
        + [r for r in res if r.activity == "quiz_item"][:1]
    )
    return {
        "micro": micro,
        "reason": reason,
        "items": [{"id": r.id, "activity": r.activity, "minutes": r.minutes, "passive": r.passive} for r in pick],
    }


def bridge(micro: str, kg: KnowledgeGraph) -> dict:
    """T3: a short active check before dependents unlock."""
    quiz = [r for r in kg.resources_for(micro) if r.activity == "quiz_item"][:1]
    items = [{"id": r.id, "activity": r.activity, "minutes": BRIDGE_MINUTES, "passive": False} for r in quiz]
    return {"micro": micro, "reason": "BRIDGE_VERIFY", "items": items}


def needed_micro(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    """Goal targets not yet proven, with their unproven ancestors, foundations first."""
    need = set()
    for t in goal.targets:
        if t in profile.locked_out_nodes or states[t].proficiency_demonstrated:
            continue
        need.add(t)
        need.update(a for a in kg.prereqs(t) if not states[a].proficiency_demonstrated)
    return [k for k in kg.topo_micro() if k in need]


def unverified(s: SkillKTState) -> bool:
    """Completed (a course or module) but not proven, and not failing: a short check, not a lesson."""
    return s.module_completed and not s.proficiency_demonstrated and s.consecutive_misses == 0


def build_week(
    profile: StudentProfile,
    goal: Goal,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    remediation: dict[str, list[str]],
) -> dict:
    """Fill the week: remediation paths first, then the goal's topics in order (a bridge check for completed ones)."""
    budget = int(profile.weekly_hours_available * 60)
    blocks: list[dict] = []
    used = 0
    placed: set[str] = set()

    def add(b: dict) -> bool:
        nonlocal used
        mins = sum(i["minutes"] for i in b["items"])
        if not b["items"] or used + mins > budget:
            return False
        blocks.append(b)
        used += mins
        return True

    for target in sorted(remediation):
        for k in remediation[target]:
            if (
                k not in placed
                and not states[k].proficiency_demonstrated
                and add(bundle(k, kg, profile, f"REMEDIATE:{target}"))
            ):
                placed.add(k)
    deferred = []
    for k in needed_micro(goal, kg, states, profile):
        if k in placed:
            continue
        if any(k in kg.descendants(t) for t in remediation):  # wait until the struggling topic is fixed
            deferred.append(k)
            continue
        b = bridge(k, kg) if unverified(states[k]) else bundle(k, kg, profile, "GOAL_PATH")
        if add(b):
            placed.add(k)
        else:
            deferred.append(k)
    return {"blocks": prereqs_first(blocks, kg), "minutes": used, "budget_minutes": budget, "deferred": deferred}


def prereqs_first(blocks: list[dict], kg: KnowledgeGraph) -> list[dict]:
    """Keep the given order, but move a block up to just before the first block that needs it.

    Remediation can skip a weak prerequisite that the goal path still schedules later in the week;
    without this pass the week would teach a topic before its prerequisite.
    """
    out = list(blocks)
    changed = True
    while changed:
        changed = False
        pos = {b["micro"]: i for i, b in enumerate(out)}
        for i, b in enumerate(out):
            late = [pos[p] for p in kg.prereqs(b["micro"]) if p in pos and pos[p] > i]
            if late:
                out.insert(i, out.pop(min(late)))
                changed = True
                break
    return out
