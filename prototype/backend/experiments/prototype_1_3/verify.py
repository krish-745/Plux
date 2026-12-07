"""Plan verifier (Module 10's verify_plan), kept independent: it imports neither the solver nor OR-Tools.

It re-checks every rule from the catalogue and the profile alone. An empty list means the plan is valid.
"""

from __future__ import annotations

from app.planner.transcript_config import CONFIG
from experiments.prototype_1_3 import ordinance
from experiments.prototype_1_3.academic_rules import Registration
from experiments.prototype_1_3.graph import KnowledgeGraph, fixed_load
from experiments.prototype_1_3.schemas import SkillKTState, StudentProfile

ACTIVE_SHARE = 0.60


def _offered(offered: str, sem: int) -> bool:
    return offered == "Both" or (offered == "Odd") == (sem % 2 == 1)


def _runs_in(course, sem: int, current: int) -> bool:
    """Written on its own, not shared with the solver: a course runs in its programme semester only; a backlog
    (programme semester already passed) can be retaken in a later semester of the same parity."""
    if course.semester is None:
        return _offered(course.semester_offered, sem)
    if course.semester >= current:
        return sem == course.semester
    return sem >= current and (sem - course.semester) % 2 == 0


def verify_plan(
    plan: dict, profile: StudentProfile, kg: KnowledgeGraph, states: dict[str, SkillKTState], rules: dict
) -> list[str]:
    v: list[str] = []
    registration = Registration(kg, profile, rules.get("academic_rules"))
    kg = registration.kg
    sems = {int(s): cs for s, cs in plan.get("semesters", {}).items()}
    placed: dict[str, int] = {}
    near_floor = profile.cgpa_known and profile.cgpa < CONFIG.cgpa_floor + CONFIG.near_floor_margin
    eligible_home = {code for code, course in registration.home.courses.items() if not registration.foreign(course)}
    v += _ide_violations({s: [c for c in cs if c in eligible_home] for s, cs in sems.items()}, registration.home)
    own = _own_courses(profile, registration.home)
    if profile.registered_courses and "semesters" in plan:  # no change to a registered semester until it ends
        now = set(sems.get(profile.current_semester, []))
        reg = set(profile.registered_courses)
        for c in sorted(now - reg):
            v.append(f"{c} added to semester {profile.current_semester} after registration")
        for c in sorted(reg - now):
            v.append(f"registered {c} removed from semester {profile.current_semester} mid-semester")
    for s, cs in sorted(sems.items()):
        if not profile.current_semester <= s <= profile.last_semester:
            v.append(f"semester {s} is outside the student's remaining semesters")
        credits = 0
        for c in cs:
            if c not in kg.courses:
                v.append(f"unknown course {c}")
                continue
            if c in placed:
                v.append(f"{c} planned twice")
            placed[c] = s
            course = kg.courses[c]
            if refusal := registration.refusal(course):
                v.append(f"{c}: {refusal}")
            if (start := registration.minor_start(course)) and s < start[0] and c not in profile.registered_courses:
                v.append(f"{c}: minor entry starts in semester {start[0]} per {start[1].reference}")
            credits += 0 if c in own else course.credits  # the programme's own courses do not use the extra headroom
            if not _runs_in(course, s, profile.current_semester):
                v.append(f"{c} is not offered in semester {s} (programme semester {course.semester})")
            if not profile.cgpa_known and course.min_cgpa > 0:
                v.append(f"{c}: CGPA_UNKNOWN (min_cgpa {course.min_cgpa})")
            elif profile.cgpa_known and profile.cgpa < course.min_cgpa:
                v.append(f"{c} needs CGPA {course.min_cgpa}")
            if c in profile.completed_courses:
                v.append(f"{c} already completed")
            if c in profile.locked_out_nodes:
                v.append(f"{c} was rejected by the student")
        cap = profile.next_sem_credit_headroom if s == profile.current_semester else rules.get("max_credits_per_sem", 8)
        if cap is not None and near_floor:
            cap = min(cap, CONFIG.normal_load_credits)
        if cap is not None and credits > cap:
            v.append(f"semester {s}: {credits} credits over the cap of {cap}")
    credit_source, hour_source = registration.total_cap, registration.contact_cap
    tot_cap = (ordinance.to_graph_credits(credit_source.row["value"]) if credit_source
               else rules.get("max_total_credits_per_sem"))
    hrs_cap = hour_source.row["value"] if hour_source else rules.get("max_contact_hours_per_sem")
    credit_ref = f" per {credit_source.reference}" if credit_source else ""
    hours_ref = f" per {hour_source.reference}" if hour_source else ""
    planned_anywhere = {c for cs in sems.values() for c in cs}  # a course moved to another term is not fixed load here
    count_home = not registration.release or registration.home.follows_programme(profile.programme)
    for s, cs in sorted(sems.items()):
        fx_cr, fx_hr = fixed_load(registration.home, profile.completed_courses, s, planned_anywhere) if count_home else (0, 0)
        known = [kg.courses[c] for c in cs if c in kg.courses]
        # EAA contact hours are outside the weekly cap (the core loop's degree rules, ported)
        load_cr = fx_cr + sum(c.credits for c in known)
        load_hr = fx_hr + sum(0.0 if c.course_type == "EAA" else c.weekly_workload_hrs for c in known)
        if tot_cap is not None and load_cr > tot_cap + 1e-9:
            v.append(f"semester {s}: {load_cr} credits in total over the cap of {tot_cap}{credit_ref}")
        if hrs_cap is not None and load_hr > hrs_cap + 1e-9:
            v.append(f"semester {s}: {load_hr} contact hours a week over the cap of {hrs_cap}{hours_ref}")
    if profile.max_remaining_credits is not None:
        left = sum(kg.courses[c].credits for c in placed if c in kg.courses)
        if left > profile.max_remaining_credits + 1e-9:
            v.append(f"{left:g} credits planned, over the remaining-credits ceiling of {profile.max_remaining_credits:g}")
    if online := registration.online_cap:
        planned = sum(kg.courses[c].credits for c in placed if c in kg.courses and kg.courses[c].mode == "online")
        cap = ordinance.to_graph_credits(online.row["value"])
        remaining = max(0, cap - registration.online_completed())
        if planned > remaining + 1e-9:
            v.append(f"{planned} planned online credits exceed the remaining allowance of {remaining} per {online.reference}")
    for c, s in placed.items():
        if c not in kg.courses:
            continue
        for p, source in registration.prerequisites(kg.courses[c]).items():
            if p in profile.completed_courses:
                continue
            if p not in placed or placed[p] >= s:
                ref = f" per {source.reference}" if source else ""
                v.append(f"{c} in semester {s} needs {p} first{ref}")
    v += _programme_violations(plan, profile, registration.home, placed)
    # an open elective is one: an extra course, or one filling the programme's own open (IDE-) slots
    electives = sum(
        1 for c in placed if c in kg.courses and registration.open_elective(kg.courses[c])
        and c not in profile.registered_courses and (c not in own or (registration.home.courses[c].elective_slot or "").startswith("IDE-"))
    )
    slots = profile.remaining_open_electives
    if near_floor:
        slots = min(slots, CONFIG.max_electives_near_floor)
    if registration.home.follows_programme(profile.programme):
        sizes = getattr(registration.home, "slot_sizes", {})
        required = 0
        for slot, options in registration.home.slots().items():
            if not slot.startswith("IDE-") or not any(
                (term := registration.home.courses[c].semester) is not None
                and profile.current_semester <= term <= profile.last_semester for c in options
            ):
                continue
            accounted = sum(c in profile.completed_courses or c in profile.registered_courses for c in options)
            required += max(0, sizes.get(slot, 1) - accounted)
        slots = max(slots, required)
    if electives > slots:
        v.append(f"{electives} open electives, only {slots} slots")
    by_slot: dict[str, list[str]] = {}
    for c in sorted(placed):
        if c in eligible_home and kg.courses[c].elective_slot:
            by_slot.setdefault(kg.courses[c].elective_slot, []).append(c)
    for slot, cs in sorted(by_slot.items()):
        # a DE the student already completed uses the slot; their past is not the plan's fault, so only new courses count
        done = sorted(k for k in profile.completed_courses if k in eligible_home and kg.courses[k].elective_slot == slot)
        size = getattr(registration.home, "slot_sizes", {}).get(slot, 1)
        if len(cs) + len(done) > size:
            v.append(f"{slot} allows {'one course' if size == 1 else f'{size} courses'}, but {', '.join(done + cs)} "
                     "are taken or planned")
    for a, b, source in registration.mutexes():
        if a in placed and b in placed and placed[a] == placed[b]:
            ref = f" per {source.reference}" if source else ""
            v.append(f"{a} and {b} cannot be taken in the same semester{ref}")

    for code, term in sorted(profile.placement_requests.items()):
        if term >= profile.current_semester and code not in profile.completed_courses and placed.get(code) != term:
            v.append(f"requested {code} is missing from semester {term}")
    week = plan.get("week", {})
    total = active = 0
    order = []
    for b in week.get("blocks", []):
        m = b["micro"]
        if m not in kg.micro:
            v.append(f"unknown micro-topic {m}")
            continue
        if states[m].proficiency_demonstrated and b["reason"] != "BRIDGE_VERIFY":
            v.append(f"{m} is already proven but planned again")
        order.append(m)
        known = {r.id for r in kg.learning.get(m, [])}
        for r in b.get("recommended", []):  # a recommendation names a real resource that covers this topic
            if r["id"] not in known:
                v.append(f"{m} recommends {r['id']}, which does not cover it")
            if not r.get("url"):
                v.append(f"{m} recommends {r['id']} with no link")
        for i in b["items"]:
            if i["id"] not in kg.resources:
                v.append(f"unknown resource {i['id']}")
            total += i["minutes"]
            active += 0 if i["passive"] else i["minutes"]
    if total > profile.weekly_hours_available * 60:
        v.append(f"week uses {total} minutes, budget {profile.weekly_hours_available * 60:.0f}")
    if total and active / total < ACTIVE_SHARE:
        v.append(f"active practice is {active / total:.0%} of the week, under {ACTIVE_SHARE:.0%}")
    for s in week.get("self_study", []):
        if s["skill"] not in kg.ext_skills:
            v.append(f"self-study names unknown skill {s['skill']}")
        v += [f"self-study {s['skill']} recommends {r['id']}, which does not cover it"
              for r in s["resources"] if r["id"] not in {x.id for x in kg.learning.get(s["skill"], [])}]
        if len(week.get("self_study", [])) > 5:
            v.append("self-study list is longer than 5")
    pos = {m: i for i, m in enumerate(order)}
    for m in order:
        for p in kg.direct_prereqs(m):
            if p in pos and pos[p] > pos[m]:
                v.append(f"{m} is planned before its prerequisite {p}")
    v += _coverage_violations(plan, profile, kg, set(placed))
    v += _standing_violations(plan, profile)
    v += _t3_violations(plan, kg, states, rules)
    for topic, offer in sorted(plan.get("options", {}).items()):
        if topic not in kg.micro:
            v.append(f"an option is offered for unknown topic {topic}")
        v += [
            f"option A for {topic} names unknown topic {k}" for k in offer["A_close_gap"]["path"] if k not in kg.micro
        ]
        b = offer.get("B_pivot")
        if b and b.get("goal") not in kg.goals:
            v.append(f"option B for {topic} names unknown goal {b.get('goal')}")
    return sorted(set(v))


def _own_courses(profile: StudentProfile, kg: KnowledgeGraph) -> set[str]:
    """The programme's compulsory courses and slot options from the current semester on (empty for another programme)."""
    if not kg.follows_programme(profile.programme):
        return set()
    cur, last = profile.current_semester, profile.last_semester
    return {
        c.code
        for c in kg.courses.values()
        if c.semester is not None and cur <= c.semester <= last and (c.course_type == "Core" or c.elective_slot)
    }


def _dept(code: str) -> str:
    """Course codes keep the department in their letters (CSX07 is CSE; kg/SCHEMA.md)."""
    return code.split("X", 1)[0]


def _ide_violations(sems: dict[int, list[str]], kg: KnowledgeGraph) -> list[str]:
    """An IDE must come from another department; a DE from the student's own (the DE lists are the programme's)."""
    own = {_dept(c.code) for c in kg.courses.values() if (c.elective_slot or "").startswith("DE-")}
    out = []
    for s, cs in sems.items():
        for c in cs:
            slot = kg.courses[c].elective_slot if c in kg.courses else None
            if slot and slot.startswith("IDE") and _dept(c) in own:
                out.append(f"{c} is from the student's own department, so it cannot fill {slot}")
    return out


def _programme_violations(plan: dict, profile: StudentProfile, kg: KnowledgeGraph, placed: dict[str, int]) -> list[str]:
    """Re-derived here, not taken from the solver: every compulsory course still ahead is planned in its semester, and
    every elective slot still ahead (and not used by a completed course) holds exactly one course. A gap is allowed
    only when the plan names it with a reason, and a rejected-options reason is checked."""
    if not kg.follows_programme(profile.programme):
        return []
    cur, last, done = profile.current_semester, profile.last_semester, profile.completed_courses
    declared = plan.get("programme", {}).get("not_placed", {})
    v = []
    for c in sorted(kg.courses.values(), key=lambda c: c.code):
        if c.course_type == "Core" and c.semester is not None and cur <= c.semester <= last and c.code not in done:
            if c.code not in placed and c.code not in declared:
                v.append(f"compulsory {c.code} (semester {c.semester}) is not planned")
    slots: dict[str, list[str]] = {}
    for c in kg.courses.values():
        if c.elective_slot:
            slots.setdefault(c.elective_slot, []).append(c.code)
    sizes = getattr(kg, "slot_sizes", {})
    for slot, opts in sorted(slots.items()):
        size = sizes.get(slot, 1)
        if size > 1:  # a group over several semesters (R049): it needs `size` courses, completed ones counting
            terms = [kg.courses[o].semester for o in opts if kg.courses[o].semester is not None]
            have = sum(1 for o in opts if o in placed or o in done)
            if any(cur <= t <= last for t in terms) and have < size and slot not in declared:
                v.append(f"elective group {slot} needs {size} courses, but {have} are taken or planned")
            tracks = getattr(kg, "slot_tracks", {}).get(slot)
            mine = {o for o in opts if o in placed or o in done}
            if tracks and mine and not any(mine <= set(cs) for cs in tracks.values()):
                v.append(f"elective group {slot} mixes tracks: {', '.join(sorted(mine))}")
            continue
        sem = kg.courses[opts[0]].semester
        if sem is None or not cur <= sem <= last or any(o in done for o in opts):
            continue
        n = sum(1 for o in opts if o in placed)
        if n == 0 and slot not in declared:
            v.append(f"elective slot {slot} (semester {sem}) has no course")
        if n == 0 and declared.get(slot) == "ALL_OPTIONS_REJECTED" and not all(o in profile.locked_out_nodes for o in opts):
            v.append(f"elective slot {slot} is said to have every option rejected, but it does not")
    return v


def _t3_violations(plan: dict, kg: KnowledgeGraph, states: dict[str, SkillKTState], rules: dict) -> list[str]:
    """Re-derive the T3 hold: no lesson may be planned while it waits on a completed-but-unproven topic.

    Written on its own (recursive, from the states) and not shared with the planner's version.
    Remediation and gap-closing paths are prescribed sequences and are exempt, as are the checks themselves.
    """
    mode = rules.get("t3_unlock", "routine")

    def closed_gate(s: SkillKTState) -> bool:
        if not (s.module_completed and not s.proficiency_demonstrated):
            return False
        if mode == "proven":
            return True
        if mode == "bridge_pass":
            return not (s.last_y_eff is not None and s.last_y_eff >= 0.70)
        return not (s.routine_unlocked and s.consecutive_misses == 0)

    memo: dict[str, set[str]] = {}

    def waits(k: str) -> set[str]:
        if k not in memo:
            w: set[str] = set()
            for p in kg.direct_prereqs(k):
                sp = states[p]
                if sp.proficiency_demonstrated:
                    continue
                if sp.module_completed:
                    if closed_gate(sp):
                        w.add(p)
                else:
                    w |= waits(p)
            memo[k] = w
        return memo[k]

    v = []
    week = plan.get("week", {})
    for b in week.get("blocks", []):
        m = b["micro"]
        if m in kg.micro and b["reason"] in ("GOAL_PATH", "COURSE_PATH") and waits(m):
            v.append(f"{m} is planned while it waits on the check for {', '.join(sorted(waits(m)))}")
    for h in week.get("held", []):
        if h["micro"] not in kg.micro:
            v.append(f"held list names unknown topic {h['micro']}")
        elif sorted(waits(h["micro"])) != sorted(h["waiting_on"]):
            v.append(f"{h['micro']} is held on {h['waiting_on']}, but it waits on {sorted(waits(h['micro']))}")
    return v


def _standing_violations(plan: dict, profile: StudentProfile) -> list[str]:
    """Re-derive the CPI standing and reject a plan whose standing is wrong. Like the coverage check, a partial plan
    with no standing field is left alone; the orchestrator always composes one."""
    from experiments.prototype_1_3 import ordinance

    want = ordinance.standing(profile.cgpa if profile.cgpa_known else None, profile.consecutive_low_cpi_semesters)
    if "standing" not in plan:
        return []
    got = plan["standing"]
    if got != want:
        return [f"standing says {got and got.get('level')}, but the CPI gives {want['level']}"]
    return []


def _coverage_violations(plan: dict, profile: StudentProfile, kg: KnowledgeGraph, planned: set[str]) -> list[str]:
    """Re-derive the coverage boundary from the catalogue and reject a plan that overstates it.

    This catches a wrong level or a dropped boundary item. It cannot catch a goal whose curator forgot
    to declare a gap: an undeclared goal is "unreviewed", and only a person can review it.
    """
    cov = plan.get("coverage")
    goal = kg.goals.get(plan.get("goal_id", ""))
    if not cov or goal is None:
        return []
    v = []
    done = set(profile.completed_courses)
    no_material = [
        t
        for t in sorted(goal.targets)
        if not any(c in done or c in planned for c in kg.courses_teaching(t)) and not kg.resources_for(t)
    ]
    missing_courses = [c for c in goal.courses if c not in kg.courses]
    gaps = bool(goal.outside_catalogue) or bool(no_material) or bool(missing_courses) or not goal.targets
    level = cov.get("level")
    if level == "full" and goal.outside_catalogue is None:
        v.append("coverage says full, but nobody has reviewed this goal")
    if level in ("full", "unreviewed") and gaps:
        v.append(f"coverage says {level}, but the catalogue has gaps for {goal.id}")
    for t in no_material:
        if t not in cov.get("topics", {}).get("no_material", []):
            v.append(f"coverage leaves out {t}, which has no course and no material")
    for area in goal.outside_catalogue or []:
        if area not in cov.get("outside_catalogue", []):
            v.append(f"coverage leaves out a declared gap: {area}")
    for group in cov.get("topics", {}).values():
        v += [f"coverage names unknown topic {t}" for t in group if t not in kg.micro]
    return v


# The app installs the core loop's degree-rules verifier here (prototype/api/programmes.install), so every plan the
# orchestrator saves is checked by experiments/core_loop_final/degree_rules/verify.py. P1_SEMESTER_PLANNER=p1_3 brings
# back this module's verify_plan, together with the old semester planner.
PLAN_VERIFIER = None


def check_plan(plan: dict, profile: StudentProfile, kg: KnowledgeGraph, states: dict[str, SkillKTState],
               rules: dict) -> list[str]:
    import os

    if PLAN_VERIFIER is not None \
            and os.environ.get("P1_SEMESTER_PLANNER", "").strip().lower() != "p1_3":
        return PLAN_VERIFIER(plan, profile, kg, states, rules)
    return verify_plan(plan, profile, kg, states, rules)
