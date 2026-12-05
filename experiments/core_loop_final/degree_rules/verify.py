"""Plan verifier (Module 10's verify_plan), kept independent: it imports neither the solver nor OR-Tools.

It re-checks every rule from the catalogue and the profile alone. An empty list means the plan is valid.
"""

from __future__ import annotations

from experiments.core_loop_final.degree_rules.backlog import Recovery
from experiments.core_loop_final.degree_rules.ordinance import (
    ECON_ELECTIVE_MIN_COURSES,
    ECON_ELECTIVE_TERMS,
    MIN_REGISTRATIONS_DEPT_ELECTIVE,
    MIN_REGISTRATIONS_OPEN_ELECTIVE,
    SEM7_ONLINE_CREDIT_THRESHOLD,
    programme_total_credits,
)
from experiments.core_loop_final.degree_rules.graph import KnowledgeGraph, fixed_load
from experiments.core_loop_final.degree_rules.schemas import SkillKTState, StudentProfile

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
    plan: dict, profile: StudentProfile, kg: KnowledgeGraph, states: dict[str, SkillKTState], rules: dict,
) -> list[str]:
    v: list[str] = []
    sems = {int(s): cs for s, cs in plan.get("semesters", {}).items()}
    from experiments.core_loop_final.degree_rules.ordinance import overload_status

    recovery = Recovery(profile, kg)
    recovery_report = plan.get("programme", {}).get("backlog_recovery", {})
    summer_repeats = recovery_report.get("summer", {})
    supplementary = recovery_report.get("supplementary", {})
    available_repeats = recovery.summer_repeats(profile, kg)
    available_exams = recovery.supplementary_exams(profile, kg)
    for code, term in summer_repeats.items():
        if available_repeats.get(code) != term:
            v.append(f"{code} has no available summer repeat after semester {term}")
    if "programme" in plan:
        for code in available_repeats.keys() - summer_repeats.keys():
            v.append(f"backlog {code} must use the available summer repeat")
        if supplementary != available_exams:
            v.append("supplementary exams must match the eligible confirmed recovery routes")
    recovery_courses = (
        recovery.pending
        | recovery.dd_improvements
        | recovery.affected.keys()
        | {c for c, course in kg.courses.items() if course.elective_slot in recovery.pending_elective_slots}
    )
    online_slots = profile.internship_online_slots
    internship_term = profile.elapsed_term(7)
    curriculum_slots = kg.slots()

    dd_improvements = recovery.dd_improvements
    compulsory = _compulsory(profile, kg) | recovery.pending | dd_improvements
    overload_policy = rules.get("course_overload") and kg.follows_programme(profile.programme)
    regular = set()
    if overload_policy:
        regular = compulsory | online_slots.keys() | kg.econ_electives
        for options in kg.slots().values():
            if not any(code in profile.completed_courses for code in options):
                regular.update(options)

    def approved_extra(code, semester):
        return overload_policy and code not in regular and (
            code in profile.approved_minor_additions.get(semester, ())
            or code == overload_status(profile, semester)["approved_course"]
        )

    minors = {profile.recorded_minor_id} if profile.recorded_minor_id else set()
    placed: dict[str, int] = {}
    for s, cs in sorted(sems.items()):
        if s > profile.academic_records.last_permitted_semester:
            v.append(f"semester {s} is beyond the permitted degree duration")
        elif not profile.current_semester <= s <= profile.last_semester:
            v.append(f"semester {s} is outside the student's remaining semesters")
        if cs and s in profile.withdrawal_terms:
            v.append(f"semester {s} is reserved for approved temporary withdrawal")
        for c in cs:
            if c not in kg.courses:
                v.append(f"unknown course {c}")
                continue
            if c in placed:
                v.append(f"{c} planned twice")
            if c in profile.completed_minor_courses:
                v.append(f"{c} is already completed on the minor transcript")
            placed[c] = s
            course = kg.courses[c]
            if recovery.blocks_registration(course, s):
                v.append(f"{c} needs first-year clearance before registration")
            minor = profile.approved_minor_additions.get(s, {}).get(c)
            if minor and overload_policy:
                minors.add(minor)
            if overload_policy and c not in regular and not approved_extra(c, s):
                v.append(f"semester {s}: {c} requires overload eligibility and course-specific approval (8.4(c))")
            if c in online_slots:
                offered = s == internship_term
            elif profile.approved_sem7_internship and course.semester == 7:
                offered = (s >= profile.elapsed_term(5) and s != internship_term
                           and (course.offered_semesters is None or s in course.offered_semesters))
            elif (profile.withdrawal_terms and rules.get("keep_curriculum_terms")
                  and course.semester is not None and c not in recovery_courses):
                offered = s == profile.elapsed_term(course.semester) and (
                    course.offered_semesters is None or s in course.offered_semesters
                )
            else:
                offered = (s in recovery.regular_offerings(course, profile)
                           if c in recovery_courses or course.offered_semesters is not None
                           else _runs_in(course, s, profile.current_semester))
                if (rules.get("keep_curriculum_terms") and course.semester is not None
                        and c not in recovery_courses):
                    offered = offered and s == course.semester
            if not offered:
                v.append(f"{c} is not offered in semester {s} (programme semester {course.semester})")
            if profile.cgpa < course.min_cgpa:
                v.append(f"{c} needs CGPA {course.min_cgpa}")
            if c in profile.completed_courses and c not in dd_improvements:
                v.append(f"{c} already completed")
            if c in summer_repeats:
                v.append(f"{c} is already planned for summer recovery")
            if c in profile.locked_out_nodes and c not in compulsory:
                v.append(f"{c} was rejected by the student")
            if course.ide_permission_denial:
                v.append(f"{c} is not open to {profile.programme} under {course.ide_permission_denial}")
            if course.ide_confirmed_terms is not None and s not in course.ide_confirmed_terms:
                v.append(f"{c} needs IDE permission confirmed for semester {s}")
            if course.is_nptel or c in profile.sem7_internship_online_electives:
                slot = online_slots.get(c)
                if (s != internship_term or slot not in curriculum_slots
                        or (course.elective_slot and course.elective_slot != slot)):
                    v.append(f"{c} needs approval as an online IDE for the semester 7 internship")
                if course.course_type == "Core":
                    v.append(f"{c} is compulsory and cannot be taken as an online IDE")
            if course.course_type in ("Dept_Elective", "Open_Elective"):
                if (course.outside_department_only or (course.elective_slot or "").startswith("IDE-")) and (
                    course.offering_department and course.offering_department == profile.programme
                ):
                    v.append(f"{c} is not open to students of {profile.programme}")
                student_status = profile.dept_elective_offerings.get(c)
                if student_status == "cancelled" or (student_status is None and course.running_status == "cancelled"):
                    v.append(f"{c} is not running")
                min_regs = (
                    MIN_REGISTRATIONS_DEPT_ELECTIVE if course.course_type == "Dept_Elective"
                    else MIN_REGISTRATIONS_OPEN_ELECTIVE
                )
                if student_status != "confirmed" and course.registrations is not None and course.registrations < min_regs:
                    v.append(f"{c} has {course.registrations} registrations, below {min_regs}")
            if ("nep" in (profile.curriculum_version or "").lower()
                    or "2020" in (profile.curriculum_version or "").lower()
                    or "revised" in (profile.curriculum_version or "").lower()):
                if (profile.programme or "").strip().lower() in ("ep", "engineering physics", "engineering_physics"):
                    if course.elective_slot == "DE-IV" and course.semester == 8 and c != "PHX110":
                        v.append(f"Engineering Physics semester 8 DE-IV allows only PHX110, found {c}")
    if len(minors) > 1:
        v.append("a student may take only one minor")
    for name, choice in profile.minor_choice_groups.items():
        used = profile.recorded_minor_id == choice.minor_id and bool(
            profile.completed_minor_courses.intersection(choice.courses)
        )
        selected = sum(
            c in placed and profile.approved_minor_additions.get(placed[c], {}).get(c) == choice.minor_id
            for c in choice.courses
        )
        if used + selected > 1:
            v.append(f"minor choice group {name} allows only one course")
    tot_cap, hrs_cap = rules.get("max_total_credits_per_sem"), rules.get("max_contact_hours_per_sem")
    planned_anywhere = {c for cs in sems.values() for c in cs}  # a course moved to another term is not fixed load here
    for s, cs in sorted(sems.items()):
        fx_cr, fx_hr = (0, 0) if rules.get("planned_load_only") else fixed_load(
            kg, profile.completed_courses, s, planned_anywhere | recovery.affected.keys() | summer_repeats.keys())
        exempt_repeats = recovery.cap_exempt_repeats(profile, s)
        known = [kg.courses[c] for c in cs if c in kg.courses and c not in exempt_repeats and not approved_extra(c, s)]
        load_cr = fx_cr + sum(0.0 if c.course_type == "EAA" else c.credits for c in known)
        load_hr = fx_hr + sum(
            0.0 if profile.junior_batch_exams.get(c.code) == "exam_only" or c.course_type == "EAA" else c.weekly_workload_hrs
            for c in known
        )
        if tot_cap is not None and load_cr > tot_cap + 1e-9:
            v.append(f"semester {s}: {load_cr} credits in total over the cap of {tot_cap}")
        if hrs_cap is not None and load_hr > hrs_cap + 1e-9:
            v.append(f"semester {s}: {load_hr} contact hours a week over the cap of {hrs_cap}")
    for c, s in placed.items():
        if c not in kg.courses:
            continue
        for p in recovery.prerequisites[c]:
            if p in profile.completed_courses or p in profile.academic_records.pending_grade_changes:
                continue
            if summer_repeats.get(p, placed.get(p, s)) >= s:
                v.append(f"{c} in semester {s} needs {p} first")
    v += _programme_violations(plan, profile, kg, placed, recovery.affected, summer_repeats, recovery)
    if "programme" in plan:
        declared = plan["programme"].get("not_placed", {})
        for code in recovery.pending:
            slot = kg.courses[code].elective_slot if code in kg.courses else None
            slot_replaced = slot and any(o in placed or o in summer_repeats for o in kg.slots().get(slot, ()))
            if code not in placed and code not in summer_repeats and not slot_replaced and code not in declared:
                v.append(f"backlog {code} has no recovery plan")
    if profile.approved_sem7_internship:
        non_online = [c for c in sems.get(internship_term, ()) if c not in online_slots]
        if non_online:
            v.append(f"semester 7 internship allows only mapped online electives, found {non_online}")
        online = (profile.completed_courses.keys() | set(sems.get(internship_term, ())))
        online &= online_slots.keys() & kg.courses.keys()
        if len(online) > 2:
            v.append("semester 7 internship allows at most 2 online IDEs")
        credits = sum(kg.courses[c].credits for c in online)
        if credits >= SEM7_ONLINE_CREDIT_THRESHOLD:
            v.append(f"semester 7 online IDE credits must total less than {SEM7_ONLINE_CREDIT_THRESHOLD}")
    econ_pool = kg.econ_requirement(profile)
    if econ_pool is not None:
        econ_terms = {profile.elapsed_term(term) for term in ECON_ELECTIVE_TERMS}
        counted = (profile.completed_courses.keys() & econ_pool) | {
            c for c, term in placed.items() if c in econ_pool and term in econ_terms
            and c not in profile.approved_minor_additions.get(term, {})
        }
        remaining = max(0, ECON_ELECTIVE_MIN_COURSES - len(counted))
        programme = plan.get("programme", {})
        if remaining and (
            "economics_electives" not in programme.get("not_placed", {})
            or programme.get("economics_electives", {}).get("remaining") != remaining
        ):
            v.append(f"BS Economics requires {ECON_ELECTIVE_MIN_COURSES} qualifying electives, found {len(counted)}")
    if profile.enforce_graduation_credits:
        req_credits = (
            profile.required_graduation_credits
            if profile.required_graduation_credits is not None
            else programme_total_credits(profile.programme)
        )
        if req_credits is not None:
            earned_major = sum(
                kg.courses[c].credits for c in profile.completed_courses
                if c in kg.courses and kg.courses[c].course_type != "EAA"
            )
            planned_major = sum(
                kg.courses[c].credits
                for s, cs in sems.items() for c in cs
                if c in kg.courses and kg.courses[c].course_type != "EAA"
                and c not in profile.completed_courses
                and c not in profile.approved_minor_additions.get(s, {})
            )
            if earned_major + planned_major + 1e-9 < req_credits:
                v.append(f"major credits {earned_major + planned_major} below graduation requirement {req_credits}")
    if profile.project_stages:
        s1, s2 = profile.project_stages
        if s1 not in profile.completed_courses and s2 in placed:
            if s1 not in placed or placed[s1] >= placed[s2]:
                v.append(f"project stage {s1} must precede {s2}")
    by_slot: dict[str, list[str]] = {}
    for c in sorted(placed):
        if c not in dd_improvements and c in kg.courses and (slot := kg.courses[c].elective_slot or online_slots.get(c)):
            by_slot.setdefault(slot, []).append(c)
    for slot, cs in sorted(by_slot.items()):
        # a DE the student already completed uses the slot; their past is not the plan's fault, so only new courses count
        done = sorted(k for k in profile.completed_courses.keys() | summer_repeats.keys()
                      if k in kg.courses and (kg.courses[k].elective_slot or online_slots.get(k)) == slot)
        if len(cs) + len(done) > 1:
            v.append(f"{slot} allows one course, but {', '.join(done + cs)} are taken or planned")
    pairs = {tuple(sorted(p)) for p in list(profile.mutex_course_pairs) + kg.mutex}
    for a, b in pairs:
        if a in placed and b in placed and placed[a] == placed[b]:
            v.append(f"{a} and {b} cannot be taken in the same semester")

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


def _compulsory(profile: StudentProfile, kg: KnowledgeGraph) -> set[str]:
    """Every compulsory course of the student's own programme not yet completed, past semesters included."""
    if not kg.follows_programme(profile.programme):
        return set()
    return {
        c.code for c in kg.courses.values()
        if c.course_type == "Core" and c.semester is not None and c.code not in profile.completed_courses
    }


def _programme_violations(plan, profile, kg, placed, affected, summer_repeats, recovery=None) -> list[str]:
    """Re-derived here, not taken from the solver: every compulsory course still ahead is planned in its semester, and
    every elective slot still ahead (and not used by a completed course) holds exactly one course. A gap is allowed
    only when the plan names it with a reason, and a rejected-options reason is checked."""
    if not kg.follows_programme(profile.programme):
        return []
    cur, last = profile.current_semester, profile.last_semester
    done = profile.completed_courses.keys() | summer_repeats.keys()
    declared = plan.get("programme", {}).get("not_placed", {})
    v = []
    for c in sorted(kg.courses.values(), key=lambda c: c.code):
        if c.course_type != "Core" or c.semester is None or c.code in done:
            continue
        term = profile.elapsed_term(c.semester)
        if (term <= last or profile.withdrawal_terms) and (term >= cur or c.code in affected):
            if c.code not in placed and c.code not in declared:
                v.append(f"compulsory {c.code} (semester {c.semester}) is not planned")
            elif c.code not in placed and declared.get(c.code) == "REJECTED_BY_STUDENT":
                v.append(f"compulsory {c.code} cannot be dropped because the student rejected it")
    slots: dict[str, list[str]] = {}
    for c in kg.courses.values():
        if c.elective_slot:
            slots.setdefault(c.elective_slot, []).append(c.code)
    for slot, opts in sorted(slots.items()):
        curriculum_sem = kg.courses[opts[0]].semester
        sem = None if curriculum_sem is None else profile.elapsed_term(curriculum_sem)
        opts = sorted(set(opts) | {c for c, mapped in profile.internship_online_slots.items() if mapped == slot})
        if (sem is None or (sem > last and not profile.withdrawal_terms)
                or (sem < cur and not any(o in affected for o in opts)
                    and not (recovery is not None and slot in recovery.pending_elective_slots))
                or any(o in done for o in opts)):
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
    from experiments.core_loop_final.degree_rules import ordinance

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
