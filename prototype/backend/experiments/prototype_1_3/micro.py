"""Module 8: weekly micro-topic plan, remediation (RA4KT + TSPP, or the plain baseline) and bundle packing.

RA4KT here follows the notes' spec A (adaptation_implementation.md), per the notes and not
checked against the RA4KT paper. It is deterministic: fixed initial values, 25 fixed steps.
"""

from __future__ import annotations

import math

import networkx as nx

from experiments.prototype_1_3 import daily_review, settings, transcript_rules
from experiments.prototype_1_3.graph import Goal, KnowledgeGraph
from experiments.prototype_1_3.kt_engine import GATE_N, MISS_RESET_AT
from experiments.prototype_1_3.rules import DEFAULT_RULES, T3_UNLOCK_MODES
from experiments.prototype_1_3.schemas import SkillKTState, StudentProfile
from experiments.prototype_1_3.stats import logit, sigmoid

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
    """A topic's current level estimate for RA4KT: the 25th-percentile bound."""
    return s.lcb_25


def _needs_remediation(s: SkillKTState) -> bool:
    """A weak prerequisite needs repair. A strong grade prior can still need a check."""
    return not s.proficiency_demonstrated and (r_orig(s) < MASK_BELOW or _repair_bridge_due(s))


def _repair_bridge_due(s: SkillKTState) -> bool:
    return bool(s.course_credited) and s.assessments_taken == 0 and r_orig(s) >= MASK_BELOW and bridge_due(s)


# ---- remediation path ----


def baseline_path(target: str, kg: KnowledgeGraph, states: dict[str, SkillKTState]) -> list[str]:
    """Every unmastered ancestor, foundations first, then the target."""
    weak = [k for k in kg.prereqs(target) if _needs_remediation(states[k])]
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
    mask = {k: _needs_remediation(states[k]) for k in hist}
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


CHECK_FORMATS = ("mcq", "msq", "short")  # what a check asks (real data)
LESSON_ACTIVE = 0.65  # a real-data lesson's active share: above the week's 60% (verify.ACTIVE_SHARE), with room


def _active_share(items) -> float:
    total = sum(r.minutes for r in items)
    return sum(r.minutes for r in items if not r.passive) / total if total else 1.0


def bundle(micro: str, kg: KnowledgeGraph, profile: StudentProfile, reason: str) -> dict:
    res = kg.resources_for(micro)
    passive = [r for r in res if r.passive]
    preferred = [r for r in passive if r.activity in profile.preferred_modalities] or passive
    ex = [r for r in res if r.activity == "active_exercise"][:1]
    quiz = [r for r in res if r.activity == "quiz_item"]
    pick = preferred[:1] + ex + quiz[:1]
    if any(r.format for r in quiz + ex):
        # real questions are short, so a lesson adds the topic's questions until it is at least LESSON_ACTIVE active;
        # without enough of them the lesson is practice only (the week's own rule is checked by the verifier)
        active = ex + quiz[:1]
        for r in quiz[1:]:
            if _active_share(preferred[:1] + active) >= LESSON_ACTIVE:
                break
            active.append(r)
        pick = (preferred[:1] if _active_share(preferred[:1] + active) >= LESSON_ACTIVE else []) + active
    out = {
        "micro": micro,
        "reason": reason,
        "items": [
            {"id": r.id, "activity": r.activity, "minutes": r.minutes, "passive": r.passive}
            | ({"format": r.format, "time_basis": r.time_basis} if r.format else {})
            for r in pick
        ],
    }
    rec = recommended(micro, kg, profile)
    if rec:
        out["recommended"] = rec
    return out


def recommended(skill: str, kg: KnowledgeGraph, profile: StudentProfile, limit: int = 3) -> list[dict]:
    """Learning resources to read, watch or practise with for a skill: not timed, not answered, not counted in the week.
    The student's preferred modality moves that kind to the front."""
    return [
        {"id": r.id, "role": r.role, "title": r.title, "url": r.url, "licence": r.licence, "course": r.course}
        for r in kg.learn_from(skill, profile.preferred_modalities, limit)
    ]


SELF_STUDY_LIMIT = 5
SELF_STUDY_MIN_PREREQ = 0.50  # the CSE prerequisites of a self-study topic should be at least this likely known


def self_study(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile) -> list[dict]:
    """Skills the goal needs that only the external material defines. They have no questions, so they cannot be
    checked or proven and stay out of the week's blocks; they are offered as a reading list, foundations first.
    A topic comes up only when its CSE prerequisites look known, and after its own external prerequisites."""
    targets = kg.ext_goal_targets.get(goal.id, {})
    if not targets:
        return []
    depth: dict[str, int] = {}

    def d(s: str, seen=()) -> int:
        if s not in depth:
            deps = [p for p in kg.ext_skills[s]["requires"] if p in kg.ext_skills and p not in seen]
            depth[s] = 1 + max((d(p, seen + (s,)) for p in deps), default=-1)
        return depth[s]

    ready = []
    for s, w in targets.items():
        if s not in kg.ext_skills or not kg.learning.get(s):
            continue
        cse_pre = [p for p in kg.ext_skills[s]["requires"] if p in states]
        if any(states[p].predicted_mean < SELF_STUDY_MIN_PREREQ for p in cse_pre):
            continue
        ready.append((d(s), -w, s))
    out = []
    for _, negw, s in sorted(ready)[:SELF_STUDY_LIMIT]:
        out.append({"skill": s, "name": kg.ext_skills[s]["name"], "area": kg.ext_skills[s]["area"], "w": -negw,
                    "resources": recommended(s, kg, profile)})
    return out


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


def bridge(micro: str, kg: KnowledgeGraph, s: SkillKTState, fresh: bool = False) -> dict:
    """T3: a check of as many separate questions as checks are left (up to three), answered in one sitting.

    Questions come in the catalogue's order (quick formats first on real data) and rotate by the checks already
    taken, so a new check asks questions not asked before while there are any. A topic with fewer questions gets what
    it has. The mock seed (questions without a format) keeps one item sized at 5 minutes per check left."""
    res = kg.resources_for(micro)
    quiz = [r for r in res if r.activity == "quiz_item"] or [r for r in res if not r.passive]
    left = min(GATE_N, max(1, GATE_N - s.assessments_taken))
    if quiz and quiz[0].format is None:  # mock seed: the original sizing
        items = [{"id": quiz[0].id, "activity": quiz[0].activity, "minutes": BRIDGE_CHECK_MINUTES * left, "passive": False}]
        return {"micro": micro, "reason": "BRIDGE_VERIFY", "checks_left": left, "items": items}
    # checks ask quick formats only (MCQ, short; product call 2026-11-14); a topic with none falls back to the rest
    quiz = [r for r in quiz if r.format in CHECK_FORMATS] or quiz
    start = s.assessments_taken % len(quiz) if quiz else 0
    pick = quiz[start:] + quiz[:start]
    if fresh:  # prerequisite checks and fresh reviews prefer unpassed items within the same rotation
        pick = [r for r in pick if r.id not in s.passed_items] + [r for r in pick if r.id in s.passed_items]
    pick = pick[:left]
    items = [
        {"id": r.id, "activity": r.activity, "minutes": r.minutes, "passive": False, "format": r.format, "time_basis": r.time_basis}
        for r in pick
    ]
    return {"micro": micro, "reason": "BRIDGE_VERIFY", "checks_left": left, "items": items}


def repair_block(topic: str, kg: KnowledgeGraph, profile: StudentProfile, state: SkillKTState, reason: str) -> dict:
    """Use an available bridge check for high, unassessed course credit on a repair path."""
    if _repair_bridge_due(state):
        check = bridge(topic, kg, state, fresh=True)
        if check["items"]:
            return check
    return bundle(topic, kg, profile, reason)


def needed_micro(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile) -> list[str]:
    """Goal targets not yet proven, with their unproven ancestors, foundations first."""
    need = set()
    for t in goal.targets:
        if t in profile.locked_out_nodes or states[t].proficiency_demonstrated:
            continue
        need.add(t)
        need.update(a for a in kg.prereqs(t) if not states[a].proficiency_demonstrated)
    return [k for k in kg.topo_micro() if k in need]


ACADEMIC_SHARE = 0.60  # default share of the week for the current semester's courses (rules: academic_share)
REPAIR_SHARE = 0.50  # with current courses: repairs (T2, T4) take at most this part of their side's time


def course_topics(
    courses: list[str], kg: KnowledgeGraph, states: dict[str, SkillKTState], profile: StudentProfile
) -> dict[str, list[str]]:
    """Each current course's topics in study order: the course's own order, each topic after its unproven
    prerequisites. An earlier topic comes in only as such a prerequisite; a topic from a course already completed is
    then a check, not a lesson (bridge_due). A topic shared by two courses goes to the first."""
    out: dict[str, list[str]] = {}
    seen: set[str] = set()
    for c in courses:
        q: list[str] = []
        for t in kg.courses[c].teaches:
            if t not in kg.micro or t in profile.locked_out_nodes or states[t].proficiency_demonstrated:
                continue
            for a in kg.prereqs(t) + [t]:  # foundations first
                if a not in seen and not states[a].proficiency_demonstrated and a not in profile.locked_out_nodes:
                    seen.add(a)
                    q.append(a)
        out[c] = q
    return out


def build_week(
    profile: StudentProfile,
    goal: Goal,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    remediation: dict[str, list[str]],
    gap_paths: dict[str, list[str]] | None = None,
    t3_unlock: str = DEFAULT_RULES["t3_unlock"],
    current_courses: list[str] | None = None,
    academic_share: float = ACADEMIC_SHARE,
    today: float | None = None,
    sprint_focus: set[str] | None = None,
) -> dict:
    """The week, computed from the current state alone.

    Time goes first to checks (they are short and other topics wait on them), then to remediation
    paths (T2), then to gap-closing paths (T4, option A), then to lessons. With current_courses (courses of the
    programme's own semesters planned this semester), lessons go first to those courses (COURSE_PATH, up to
    academic_share of the week) and then to the goal (GOAL_PATH); time one side leaves unused goes to the other.
    Without them (the mock seed), lessons are the goal's topics in order, as before.
    A topic is left out with a stated reason: `held` (waits on a check, T3), `deferred` (waits on a
    struggling topic, or no time left this week) or `no_material` (nothing in the catalogue to schedule).
    """
    gap_paths = gap_paths or {}
    budget = int(profile.weekly_hours_available * 60)
    goal_needed = needed_micro(goal, kg, states, profile)
    own = [c for c in (current_courses or []) if c in kg.courses and kg.courses[c].semester is not None]
    per_course = course_topics(own, kg, states, profile) if own else {}
    sprint_deferred = []
    if sprint_focus is not None:
        candidates = list(dict.fromkeys(goal_needed + [t for ts in per_course.values() for t in ts]))
        sprint_deferred = [t for t in candidates if t not in sprint_focus]
        per_course = {c: [t for t in ts if t in sprint_focus] for c, ts in per_course.items()}
        goal_needed = [t for t in goal_needed if t in sprint_focus]
    serves = {t: c for c, ts in per_course.items() for t in ts}
    # interleaved across courses, for the leftover pass and the order shown
    academic = [q[i] for i in range(max((len(q) for q in per_course.values()), default=0)) for q in per_course.values() if i < len(q)]
    needed = list(dict.fromkeys(academic + goal_needed))
    need_set = set(needed)
    waiting = t3_holds(kg, states, [k for k in kg.topo_micro() if k in need_set], t3_unlock)  # needs foundations first
    # A missed placement/restart probe sets a repair priority. Use the same prerequisite path
    # and budget as practice-triggered repairs, without changing the student's saved choices.
    checked_gaps = {
        k: baseline_path(k, kg, states) for k in needed
        if states[k].check_belief and states[k].check_belief.needs_work
        and not states[k].proficiency_demonstrated and k not in remediation and k not in gap_paths
    }
    repairs = {**checked_gaps, **remediation}
    fixing = sorted(set(repairs) | set(gap_paths))  # topics being repaired: their dependents wait
    paths = [(f"REMEDIATE:{t}", repairs[t]) for t in sorted(repairs)]
    paths += [(f"CLOSE_GAP:{t}", gap_paths[t]) for t in sorted(gap_paths)]
    if sprint_focus is not None:
        paths = [(reason, path) for reason, path in paths if reason.split(":", 1)[1] in sprint_focus]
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

    held, deferred = [], sprint_deferred

    def lessons(keys: list[str], reason: str, cap: int) -> None:
        """Lessons (and checks that come due) for keys, in order, while this side's minutes stay under cap."""
        nonlocal used
        start = used
        for k in keys:
            if k in chosen or k in no_material or k in {h["micro"] for h in held}:
                continue
            if k in behind_a_fix:
                deferred.append(k)
                continue
            if k in waiting and not bridge_due(states[k]):
                held.append({"micro": k, "waiting_on": waiting[k]})
                continue
            due = bridge_due(states[k])
            b = bridge(k, kg, states[k], fresh=True) if due else bundle(k, kg, profile, reason)
            if reason == "COURSE_PATH":
                b["course"] = serves[k]
                if not due:  # T043: the prerequisites' grades change the time, never the check
                    b = transcript_rules.scale_bundle(b, *transcript_rules.lesson_pct(serves[k], kg, profile))
            mins = sum(i["minutes"] for i in b["items"])
            if used - start + mins > cap or not add(k, b):
                deferred.append(k)

    # 0. D017 review ladder: a proven topic whose review day has come gets one short check, ahead of everything
    reviews = []
    if today is not None and settings.ACTIVE["review_ladder"]:
        due = [i for i in daily_review.due_reviews(states, today) if i.topic in kg.micro]  # T137: one source
        for k in [i.topic for i in due[: settings.REVIEW_CAP_PER_WEEK]]:
            if add(k, bridge(k, kg, states[k], fresh=settings.ACTIVE["review_pick"] == "fresh")):
                reviews.append(k)
    # 1. checks first: nothing may wait on a check that is not in the week. With current courses, each course's
    # checks come inside that course's own share (step 4), ahead of its lessons
    for k in [] if own else goal_needed:
        if bridge_due(states[k]) and k not in on_a_path and k not in behind_a_fix:
            add(k, bridge(k, kg, states[k], fresh=True))
    # 2. and 3. prescribed paths are sequences of their own, so their blocks are not held by T3
    def repair(side_paths: list[tuple[str, list[str]]], cap: int, course_of=None) -> None:
        """Repair paths in order while they stay under cap; a path cut short continues next week."""
        start = used
        for reason, path in side_paths:
            for k in path:
                if states[k].proficiency_demonstrated or k in chosen:
                    continue
                b = repair_block(k, kg, profile, states[k], reason)
                if course_of:
                    b["course"] = course_of(reason)
                if used - start + sum(i["minutes"] for i in b["items"]) > cap:
                    return
                add(k, b)

    if not own:
        repair(paths, budget)
    # 4. lessons: the current semester's courses up to their share, then the goal, then whatever time is left over
    if own:
        # a repair counts on the side it serves: a current course's topic (or one it leads to) or the goal
        def target_course(reason: str) -> str | None:
            t = reason.split(":", 1)[1]
            return serves.get(t) or next((serves[d] for d in sorted(kg.descendants(t)) if d in serves), None)

        acad_paths = [(r, p) for r, p in paths if target_course(r)]
        goal_paths = [(r, p) for r, p in paths if not target_course(r)]
        share = int(budget * academic_share)
        repair(acad_paths, int(share * REPAIR_SHARE), target_course)
        # every current course gets an equal slice of what is left of the academic share, so each one moves every week
        slice_ = max(0, share - used) // len(own)
        for c in own:
            lessons(per_course[c], "COURSE_PATH", slice_)
        deferred[:] = [k for k in deferred if k not in chosen]
        lessons(academic, "COURSE_PATH", max(0, share - used))  # the share's remainder
        deferred[:] = [k for k in deferred if k not in chosen]
        goal_start = used
        repair(goal_paths, int((budget - goal_start) * REPAIR_SHARE))
        lessons(goal_needed, "GOAL_PATH", budget - used)
        repair(acad_paths + goal_paths, budget - used, lambda r: target_course(r))  # repairs left over, if time
        deferred[:] = [k for k in deferred if k not in chosen]
        lessons(academic, "COURSE_PATH", budget - used)
    else:
        lessons(goal_needed, "GOAL_PATH", budget - used)
    deferred = list(dict.fromkeys(k for k in deferred if k not in chosen))

    # order shown: paths first as given, then the rest foundations first
    order = list(reviews) + [k for _, path in paths for k in path if k in chosen]
    order += [k for k in needed if k in chosen and k not in order]
    order = list(dict.fromkeys(order))
    week = {
        "blocks": exam_order([chosen[k] for k in order], kg, first=reviews),
        "minutes": used,
        "budget_minutes": budget,
        "deferred": deferred,
        "held": held,
        "unverified": [k for k in needed if flagged(states[k])],
        "no_material": no_material,
        "self_study": self_study(goal, kg, states, profile),
        # due a check, but the catalogue has no question for it: it cannot be confirmed until one is written
        "no_check_material": [
            k for k in needed if bridge_due(states[k]) and not any(not r.passive for r in kg.resources_for(k))
        ],
    }
    if reviews:  # only under the D017 ladder, so baseline plans keep their shape
        week["reviews_due"] = reviews
    return order_week_by_interest(week, kg, profile.interests)


FREE_REASONS = ("COURSE_PATH", "GOAL_PATH")  # lesson blocks nothing forces into a slot; checks, repairs, reviews stay put


def order_week_by_interest(week: dict, kg: KnowledgeGraph, interests: list[str]) -> dict:
    """Rank scheduled lessons within exam priority, retaining the order before interest edits."""
    blocks = week["blocks"]
    base_order = week.get("interest", {}).get("base_order")
    if base_order:
        by_topic = {block["micro"]: block for block in blocks}
        blocks = [by_topic[topic] for topic in base_order]
    ordered, interest = apply_interest(blocks, kg, interests)
    if ordered != blocks:
        ordered = exam_order(ordered, kg, first=week.get("reviews_due", ()))
        old_positions = {block["micro"]: i for i, block in enumerate(blocks)}
        interest["moved_earlier"] = [
            block["micro"] for i, block in enumerate(ordered)
            if block["micro"] in interest["declared"] and i < old_positions[block["micro"]]
        ]
    if ordered != blocks:
        interest["base_order"] = [block["micro"] for block in blocks]
    return {**week, "blocks": ordered, "interest": interest}


def apply_interest(blocks: list[dict], kg: KnowledgeGraph, interests: list[str]) -> tuple[list[dict], dict]:
    """Order only: declared topics take the earliest free lesson slots, their prerequisites still before them.

    Blocks that are not free keep their slots. Nothing is added, dropped or rescored, and no state is read or
    written, so proof stays evidence-only. Stable: the same input gives the same order.
    """
    declared = list(dict.fromkeys(interests))
    out = list(blocks)
    free = [i for i, b in enumerate(blocks) if b["reason"] in FREE_REASONS]
    if declared and free:
        lessons = [blocks[i] for i in free]
        ranked = [b for b in lessons if b["micro"] in declared] + [b for b in lessons if b["micro"] not in declared]
        for i, b in zip(free, ranked):
            out[i] = b
        out = prereqs_first(out, kg)
    before = {b["micro"]: i for i, b in enumerate(blocks)}
    after = {b["micro"]: i for i, b in enumerate(out)}
    moved = [m for m in after if m in declared and after[m] < before[m]]
    return out, {"declared": declared, "moved_earlier": moved}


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


def exam_order(blocks: list[dict], kg: KnowledgeGraph, first=()) -> list[dict]:
    """Earlier exams first, then every prerequisite (checked or not) still before its dependent.

    A block's exam day is its course's `exam_day` (set on the lesson block as `course`). Blocks of the same day keep
    their given order; blocks with no dated course follow the dated ones; `first` (due reviews) stay at the front.
    With no dated block the order is untouched except for `prereqs_first`, so plans without dates keep their shape.
    """
    day = lambda b: getattr(kg.courses.get(b.get("course")), "exam_day", None)  # noqa: E731
    if all(day(b) is None for b in blocks):
        return prereqs_first(blocks, kg)
    key = lambda b: (0, 0.0) if b["micro"] in first else (1, day(b)) if day(b) is not None else (2, 0.0)  # noqa: E731
    return prereqs_first(sorted(blocks, key=key), kg)  # sorted is stable: ties keep the given order


def explain_path(kg: KnowledgeGraph, target: str) -> dict:
    """The route behind a topic, walked back along its prerequisite edges (O6).

    `gated` while any edge on that route is unchecked (G-EDGE); the ordered path once every edge is checked.
    """
    if target not in kg.micro:
        return {"error": f"no topic {target!r}"}
    nodes = nx.ancestors(kg.G_kc, target) | {target}
    edges = sorted([p, m] for p, m in kg.G_kc.edges if p in nodes and m in nodes)
    unchecked = [e for e in edges if not kg.edge_checked(*e)]
    if unchecked:
        return {"status": "gated", "target": target, "unchecked": unchecked,
                "reason": f"{len(unchecked)} prerequisite edge(s) on this route are not checked yet"}
    path = sorted(nodes, key=lambda n: kg._topo_pos.get(n, 0))
    return {"status": "ok", "target": target, "path": path, "edges": edges}
