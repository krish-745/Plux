"""Module 8: weekly micro-topic plan, remediation (RA4KT + TSPP, or the plain baseline) and bundle packing.

RA4KT here follows the notes' spec A (adaptation_implementation.md), per the notes and not
checked against the RA4KT paper. It is deterministic: fixed initial values, 25 fixed steps.
"""

from __future__ import annotations

import math

from experiments.prototype_1.graph import Goal, KnowledgeGraph
from experiments.prototype_1.kt_engine import GATE_N, MISS_RESET_AT
from experiments.prototype_1.rules import DEFAULT_RULES, T3_UNLOCK_MODES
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
BRIDGE_CHECK_MINUTES = 5
BRIDGE_MINUTES = 15  # a full check: three quick items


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


def flagged(s: SkillKTState) -> bool:
    """T3's condition: completed (a course or a module) but proficiency not demonstrated."""
    return s.module_completed and not s.proficiency_demonstrated


def bridge_due(s: SkillKTState) -> bool:
    """A flagged topic that is not failing gets a short check instead of a lesson."""
    return flagged(s) and s.consecutive_misses == 0


def gate_open(s: SkillKTState, mode: str) -> bool:
    """Whether a flagged topic lets its dependents start. The topic stays flagged until it is proven.

    routine      the notes' routine-progression gate (P(L) >= 0.85 and N >= 3), and the latest result not a miss
    proven       never while flagged: only demonstrated proficiency opens it
    bridge_pass  the latest assessed result is a clear pass (>= 0.70): the simplest rule
    """
    if mode == "proven":
        return False
    if mode == "bridge_pass":
        return s.last_y_eff is not None and s.last_y_eff >= MISS_RESET_AT
    if mode == "routine":
        return s.routine_unlocked and s.consecutive_misses == 0
    raise ValueError(f"unknown t3_unlock mode {mode!r}; have {T3_UNLOCK_MODES}")


def t3_holds(kg: KnowledgeGraph, states: dict[str, SkillKTState], needed: list[str], mode: str) -> dict[str, list[str]]:
    """For each needed topic, the nearest flagged prerequisites whose check must be passed first.

    The hold is keyed on the flag, not on whether a check or a lesson is scheduled, so a failed check
    never releases dependents. It stops at a proven topic and passes through an ordinary unproven one.
    """
    waiting: dict[str, set[str]] = {}
    for k in needed:  # foundations first, so a prerequisite is always computed before its dependents
        w: set[str] = set()
        for p in kg.direct_prereqs(k):
            sp = states[p]
            if sp.proficiency_demonstrated:
                continue
            if flagged(sp):
                if not gate_open(sp, mode):
                    w.add(p)
            else:
                w |= waiting.get(p, set())
        waiting[k] = w
    return {k: sorted(w) for k, w in waiting.items() if w}


def bridge(micro: str, kg: KnowledgeGraph, s: SkillKTState) -> dict:
    """T3: a 15-minute check of up to three quick items (5 minutes each); fewer once some are done."""
    res = kg.resources_for(micro)
    check = [r for r in res if r.activity == "quiz_item"][:1] or [r for r in res if not r.passive][:1]
    left = min(GATE_N, max(1, GATE_N - s.assessments_taken))
    items = [
        {"id": r.id, "activity": r.activity, "minutes": BRIDGE_CHECK_MINUTES * left, "passive": False} for r in check
    ]
    return {"micro": micro, "reason": "BRIDGE_VERIFY", "checks_left": left, "items": items}


def needed_micro(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    """Goal targets not yet proven, with their unproven ancestors, foundations first."""
    need = set()
    for t in goal.targets:
        if t in profile.locked_out_nodes or states[t].proficiency_demonstrated:
            continue
        need.add(t)
        need.update(a for a in kg.prereqs(t) if not states[a].proficiency_demonstrated)
    return [k for k in kg.topo_micro() if k in need]


def build_week(
    profile: StudentProfile,
    goal: Goal,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    remediation: dict[str, list[str]],
    gap_paths: dict[str, list[str]] | None = None,
    t3_unlock: str = DEFAULT_RULES["t3_unlock"],
) -> dict:
    """The week, computed from the current state alone.

    Time goes first to checks (they are short and other topics wait on them), then to remediation
    paths (T2), then to gap-closing paths (T4, option A), then to the goal's topics in order.
    A topic is left out with a stated reason: `held` (waits on a check, T3), `deferred` (waits on a
    struggling topic, or no time left this week) or `no_material` (nothing in the catalogue to schedule).
    """
    gap_paths = gap_paths or {}
    budget = int(profile.weekly_hours_available * 60)
    needed = needed_micro(goal, kg, states, profile)
    waiting = t3_holds(kg, states, needed, t3_unlock)
    fixing = sorted(set(remediation) | set(gap_paths))  # topics being repaired: their dependents wait
    paths = [(f"REMEDIATE:{t}", remediation[t]) for t in sorted(remediation)]
    paths += [(f"CLOSE_GAP:{t}", gap_paths[t]) for t in sorted(gap_paths)]
    on_a_path = {k for _, path in paths for k in path}
    behind_a_fix = {k for k in needed if any(k in kg.descendants(t) for t in fixing)}
    no_material = [k for k in needed if not kg.resources_for(k)]

    chosen: dict[str, dict] = {}
    used = 0

    def add(k: str, b: dict) -> bool:
        nonlocal used
        mins = sum(i["minutes"] for i in b["items"])
        if k in chosen or not b["items"] or used + mins > budget:
            return False
        chosen[k] = b
        used += mins
        return True

    # 1. checks first: nothing may wait on a check that is not in the week
    for k in needed:
        if bridge_due(states[k]) and k not in on_a_path and k not in behind_a_fix:
            add(k, bridge(k, kg, states[k]))
    # 2. and 3. prescribed paths are sequences of their own, so their blocks are not held by T3
    for reason, path in paths:
        for k in path:
            if not states[k].proficiency_demonstrated:
                add(k, bundle(k, kg, profile, reason))
    # 4. the goal's remaining topics, foundations first
    held, deferred = [], []
    for k in needed:
        if k in chosen or k in no_material:
            continue
        if k in behind_a_fix:
            deferred.append(k)
        elif bridge_due(states[k]):
            deferred.append(k)  # its check did not fit this week
        elif k in waiting:
            held.append({"micro": k, "waiting_on": waiting[k]})
        elif not add(k, bundle(k, kg, profile, "GOAL_PATH")):
            deferred.append(k)

    # order shown: paths first as given, then the rest foundations first
    order = [k for _, path in paths for k in path if k in chosen]
    order += [k for k in needed if k in chosen and k not in order]
    order = list(dict.fromkeys(order))
    return {
        "blocks": prereqs_first([chosen[k] for k in order], kg),
        "minutes": used,
        "budget_minutes": budget,
        "deferred": deferred,
        "held": held,
        "unverified": [k for k in needed if flagged(states[k])],
        "no_material": no_material,
    }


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
